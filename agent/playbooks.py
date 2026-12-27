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
        return list(self._playbooks)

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
    if not missing or not re.search(r"(?:select|config|expects|transformation)", text):
        return []
    log_ids = _ids(records, {"query_logs"})
    support_ids = _ids(records, {"get_pipeline_config", "get_git_diff", "get_lineage"})
    replacement = re.search(r"(?:rename|renamed|present).*?['\"]([^'\"]+)['\"]", text)
    root = f"The configured transformation expects field '{missing.group(1)}', but logs report that field as absent"
    if replacement:
        root += f" while a changed field '{replacement.group(1)}' is present in the retrieved change evidence"
    return [CandidateHypothesis(hypothesis=root, supporting_evidence=_ids(records, {"get_alert_context"}) + log_ids + support_ids)]


def _false_alarm(records: Sequence[EvidenceRecord]) -> List[CandidateHypothesis]:
    text = _text(records)
    structured_failure = any(
        isinstance(record.content, dict) and (
            str(record.content.get("level", "")).upper() in {"ERROR", "CRITICAL", "FATAL", "WARN"}
            or str(record.content.get("job_state", record.content.get("status", ""))).lower() in {"failed", "crashed"}
        ) for record in records
    )
    if structured_failure:
        return []
    structured_success = any(
        isinstance(record.content, dict) and str(record.content.get("job_state", record.content.get("status", ""))).lower() in {"succeeded", "completed"}
        for record in records
    )
    if not (structured_success or ("starting" in text and ("completed" in text or "baseline" in text))) or not re.search(r"maintenance|schedule", text):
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
    matching = [record for record in records if re.search(r"\b429\b|rate limit|upstream .*5xx|\b5\d{2}\b|timed out|connection refused", str(record.content).lower())]
    if not matching:
        return []
    return [CandidateHypothesis(hypothesis="API rate limiting or an upstream dependency failure is indicated by retrieved evidence.", supporting_evidence=_ids(matching))]


def _sql(records: Sequence[EvidenceRecord]) -> List[CandidateHypothesis]:
    text = _text(records)
    if not re.search(r"syntax error|division by zero|type mismatch|null constraint|constraint violation", text):
        return []
    return [CandidateHypothesis(hypothesis="SQL or transformation execution error detected in retrieved evidence.", supporting_evidence=_ids(records))]


def default_registry() -> PlaybookRegistry:
    return PlaybookRegistry([
        FailurePlaybook("schema_or_contract_change", "data pipeline schema", "HIGH", ["query_logs", "get_pipeline_config", "get_git_diff"], _schema),
        FailurePlaybook("scheduled_or_false_alarm", "scheduled workload", "LOW", ["query_logs", "get_pipeline_config"], _false_alarm),
        FailurePlaybook("auth_permissions_connectivity", "auth / permissions / connectivity", "HIGH", ["query_logs"], _auth),
        FailurePlaybook("api_rate_limit_or_dependency", "API rate-limit / external dependency", "HIGH", ["query_logs"], _rate_limit),
        FailurePlaybook("sql_or_transformation_error", "data transformation", "HIGH", ["query_logs", "get_pipeline_config"], _sql),
    ])
