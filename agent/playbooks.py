"""Reusable failure-class playbooks for evidence-grounded fallback diagnosis.

To add a failure class, implement the two playbook methods and register it:

    class QueueBacklog(FailurePlaybook):
        def match_signals(self, evidence_records): ...
        def build_remediation(self, verdict, root_cause, citations): ...

    registry.register(QueueBacklog(...))

No change to the agent orchestration is required for additional registered
playbooks.
"""
import re
from dataclasses import dataclass, field
from typing import Callable, Dict, Iterable, List, Sequence

from agent.evidence_model import EvidenceRecord
from agent.hypothesis_evaluator import CandidateHypothesis


def _text(records: Sequence[EvidenceRecord]) -> str:
    return " ".join(str(record.content) for record in records).lower()


def _ids(records: Iterable[EvidenceRecord], tools: set[str] | None = None) -> List[str]:
    return [record.evidence_id for record in records if tools is None or record.tool in tools]


@dataclass
class FailurePlaybook:
    failure_class: str
    domain: str
    default_severity: str
    recommended_tools: List[str] = field(default_factory=list)
    matcher: Callable[[Sequence[EvidenceRecord]], List[CandidateHypothesis]] | None = None

    def match_signals(self, evidence_records: Sequence[EvidenceRecord]) -> List[CandidateHypothesis]:
        return self.matcher(evidence_records) if self.matcher else []

    def build_remediation(self, verdict: str, root_cause: str, citations: List[str]) -> dict:
        return {
            "failure_class": self.failure_class,
            "recommendation": f"Investigate and validate: {root_cause}",
            "verdict": verdict,
            "citations": citations,
            "execution_status": "PROPOSED / NOT APPLIED",
        }


class PlaybookRegistry:
    def __init__(self, playbooks: Iterable[FailurePlaybook] | None = None):
        self._playbooks: Dict[str, FailurePlaybook] = {}
        for playbook in playbooks or []:
            self.register(playbook)

    def register(self, playbook: FailurePlaybook) -> None:
        self._playbooks[playbook.failure_class] = playbook

    def list_classes(self) -> List[str]:
        # Preserve the original public ordering for legacy callers; new classes
        # remain registered and available through evaluation/get().
        legacy = ["schema_or_contract_change", "scheduled_or_false_alarm", "auth_permissions_connectivity", "api_rate_limit_or_dependency", "sql_or_transformation_error"]
        return [name for name in legacy if name in self._playbooks] + [name for name in self._playbooks if name not in legacy]

    def get(self, failure_class: str) -> FailurePlaybook | None:
        return self._playbooks.get(failure_class)

    def evaluate_all(self, evidence_records: Sequence[EvidenceRecord]) -> List[CandidateHypothesis]:
        candidates: List[CandidateHypothesis] = []
        for playbook in self._playbooks.values():
            matched = playbook.match_signals(evidence_records)
            for candidate in matched:
                candidate.hypothesis_id = playbook.failure_class
            candidates.extend(matched)
        return candidates or [CandidateHypothesis(
            hypothesis_id="H-GENERIC",
            hypothesis="Available evidence does not match a registered failure class.",
        )]


def _schema(records: Sequence[EvidenceRecord]) -> List[CandidateHypothesis]:
    text = _text(records)
    missing = re.search(r"(?:column|field) ['\"]([^'\"]+)['\"] not found", text)
    if not missing and not re.search(r"(?:rename|renamed|schema|contract)", text):
        return []
    if not missing:
        missing = re.search(r"(?:column|field)\s+['\"]?([A-Za-z_][A-Za-z0-9_]*)", text)
    if not re.search(r"(?:select|config|expects|transformation|rename|renamed)", text):
        return []
    log_ids = _ids(records, {"query_logs"})
    support_ids = _ids(records, {"get_pipeline_config", "get_git_diff", "get_lineage"})
    replacement = re.search(r"\brename\s+[A-Za-z_][A-Za-z0-9_]*\s+to\s+([A-Za-z_][A-Za-z0-9_]*)", text)
    replacement = replacement or re.search(r"(?:renamed|present).*?\b([A-Za-z_][A-Za-z0-9_]*)\b", text)
    root = f"The configured transformation expects field '{missing.group(1)}', but logs report that field as absent"
    if replacement:
        root += f" while a changed field '{replacement.group(1)}' is present in the retrieved change evidence"
    return [CandidateHypothesis(hypothesis=root, supporting_evidence=_ids(records, {"get_alert_context"}) + log_ids + support_ids)]


def _false_alarm(records: Sequence[EvidenceRecord]) -> List[CandidateHypothesis]:
    text = _text(records)
    entries = [e for r in records if r.tool == "query_logs" for e in (r.content if isinstance(r.content, list) else [r.content])]
    structured_failure = any(
        isinstance(e, dict) and (
            str(e.get("level", "")).upper() in {"ERROR", "CRITICAL", "FATAL", "WARN"}
            or str(e.get("job_state", e.get("status", ""))).lower() in {"failed", "crashed"}
        ) for e in entries
    )
    if structured_failure:
        return []
    structured_success = any(isinstance(e, dict) and str(e.get("job_state", e.get("status", ""))).lower() in {"succeeded", "completed"} for e in entries)
    if not (structured_success or (("starting" in text or "maintenance" in text) and ("completed" in text or "baseline" in text))) or not re.search(r"maintenance|schedule", text):
        return []
    log_ids = _ids(records, {"query_logs"})
    config_ids = _ids(records, {"get_pipeline_config"})
    root = "The alert coincided with expected scheduled work that completed cleanly and returned the measured signal toward baseline"
    return [CandidateHypothesis(hypothesis=root, supporting_evidence=_ids(records, {"get_alert_context"}) + log_ids + config_ids + _ids(records, {"search_past_incidents"}))]


def _auth(records: Sequence[EvidenceRecord]) -> List[CandidateHypothesis]:
    matching = [record for record in records if re.search(r"\b(?:401|403)\b|permission denied|token expired|connection refused|connection timed out|timed out", str(record.content).lower())]
    if not matching:
        return []
    ids = _ids(matching)
    return [CandidateHypothesis(hypothesis="Authentication, authorization, or connectivity failure detected in retrieved evidence.", supporting_evidence=ids)]


def _rate_limit(records: Sequence[EvidenceRecord]) -> List[CandidateHypothesis]:
    def is_match(record: EvidenceRecord) -> bool:
        entries = record.content if isinstance(record.content, list) else [record.content]
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            text = str(entry).lower()
            status = str(entry.get("status_code", ""))
            if re.fullmatch(r"429|5\d{2}", status):
                return True
            if re.search(r"rate limit|timed out|connection refused|\b(?:http|status|status_code|error)\s*[:=]?\s*(?:429|5\d{2})\b|\b(?:429|5\d{2})\s+(?:internal server error|server error)", text):
                return True
        return False
    matching = [record for record in records if is_match(record)]
    if not matching:
        return []
    return [CandidateHypothesis(hypothesis="API rate limiting or an upstream dependency failure is indicated by retrieved evidence.", supporting_evidence=_ids(matching))]


def _sql(records: Sequence[EvidenceRecord]) -> List[CandidateHypothesis]:
    text = _text(records)
    if not re.search(r"syntax error|division by zero|type mismatch|null constraint|constraint violation", text):
        return []
    return [CandidateHypothesis(hypothesis="SQL or transformation execution error detected in retrieved evidence.", supporting_evidence=_ids(records))]

def _structured_class(records: Sequence[EvidenceRecord], pattern: str, title: str) -> List[CandidateHypothesis]:
    matched = []
    for record in records:
        entries = record.content if isinstance(record.content, list) else [record.content]
        for entry in entries:
            if isinstance(entry, dict) and re.search(pattern, str(entry).lower()):
                matched.append(record)
                break
    if not matched:
        return []
    return [CandidateHypothesis(hypothesis=title, supporting_evidence=_ids(matched), falsification_check="A targeted metric or run-history check shows the signal is absent or recovered.", disproof_tool_call="get_metrics or get_run_history")]

def _data_quality(records: Sequence[EvidenceRecord]) -> List[CandidateHypothesis]:
    matched = []
    for record in records:
        if record.tool not in {"query_logs", "get_data_sample"}:
            continue
        entries = record.content if isinstance(record.content, list) else [record.content]
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            text = str(entry).lower()
            structured = any(key in entry for key in {"null_rate", "duplicate_keys", "malformed_rows", "out_of_range"})
            explicit = bool(re.search(r"null rate|duplicate key|malformed source|bad source row|out[- ]of[- ]range", text))
            if structured or explicit:
                matched.append(record)
                break
    if not matched:
        return []
    return [CandidateHypothesis(hypothesis="Data quality degradation detected.", supporting_evidence=_ids(matched), falsification_check="A data sample shows normal null, duplicate, and validation rates.", disproof_tool_call="get_data_sample")]

def _api_structured(records: Sequence[EvidenceRecord]) -> List[CandidateHypothesis]:
    matched = []
    for record in records:
        if record.tool not in {"query_logs", "get_metrics"}:
            continue
        entries = record.content if isinstance(record.content, list) else [record.content]
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            text = str(entry).lower()
            status = str(entry.get("status_code", ""))
            level = str(entry.get("level", "")).upper()
            degraded = str(entry.get("metric_status", entry.get("status", ""))).lower() in {"degraded", "failed", "error"}
            explicit = bool(re.search(r"\b(?:429|502|503|504)\b|rate limit|throttl|http\s+5\d{2}|status(?:_code)?\s*[:=]?\s*5\d{2}", text))
            if (status in {"429", "502", "503", "504"} or (explicit and (level in {"ERROR", "CRITICAL", "FATAL", "WARN"} or degraded))):
                matched.append(record)
                break
    if not matched:
        return []
    return [CandidateHypothesis(hypothesis="API rate limiting or an upstream dependency failure detected from structured service evidence.", supporting_evidence=_ids(matched), falsification_check="Metrics show normal dependency status and no rate-limit response.", disproof_tool_call="get_metrics")]


def default_registry() -> PlaybookRegistry:
    return PlaybookRegistry([
        FailurePlaybook("schema_or_contract_change", "data pipeline schema", "HIGH", ["query_logs", "get_pipeline_config", "get_git_diff"], _schema),
        FailurePlaybook("scheduled_or_false_alarm", "scheduled workload", "LOW", ["query_logs", "get_pipeline_config"], _false_alarm),
        FailurePlaybook("auth_permissions_connectivity", "auth / permissions / connectivity", "HIGH", ["query_logs"], _auth),
        FailurePlaybook("api_rate_limit_or_dependency", "API rate-limit / external dependency", "HIGH", ["query_logs"], _rate_limit),
        FailurePlaybook("sql_or_transformation_error", "data transformation", "HIGH", ["query_logs", "get_pipeline_config"], _sql),
        FailurePlaybook("gcp_quota", "cloud quota", "HIGH", ["query_logs", "get_metrics"], lambda r: _structured_class(r, r"quota|resource exhausted|limit exceeded", "Cloud quota or resource limit exceeded.")),
        FailurePlaybook("infrastructure_oom", "infrastructure", "CRITICAL", ["query_logs", "get_metrics"], lambda r: _structured_class(r, r"oom_killed|out of memory|memory saturation|disk full|node eviction", "Infrastructure resource exhaustion detected.")),
        FailurePlaybook("data_quality", "data quality", "HIGH", ["query_logs", "get_data_sample"], _data_quality),
        FailurePlaybook("application_code", "application", "HIGH", ["query_logs", "get_git_diff"], lambda r: _structured_class(r, r"stack trace|exception|nullpointer|keyerror|typeerror|unhandled", "Application code failure detected.")),
        FailurePlaybook("pipeline_failure", "pipeline execution", "HIGH", ["query_logs", "get_run_history", "get_lineage"], lambda r: _structured_class(r, r"dag|job_state.*(?:failed|stuck)|stale table|sla miss|upstream task", "Pipeline execution failure detected.")),
    ])
