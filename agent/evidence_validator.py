"""Deterministic evidence, citation, contradiction, and confidence checks."""
import re
import json
from datetime import datetime
from typing import Any, Dict, Iterable, List

def evidence_index(evidence: Iterable[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    return {item["tool_call_id"]: item for item in evidence if item.get("tool_call_id")}

def classify_evidence(tool: str) -> str:
    if tool in {"get_alert_context", "query_logs"}:
        return "DIRECT"
    if tool == "search_past_incidents":
        return "HISTORICAL"
    return "SUPPORTING"

def citation_ids(text: Any) -> List[str]:
    return re.findall(r"\bTC-\d{3}\b", str(text or ""))

def validate_citations(report: Dict[str, Any], evidence: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    evidence = list(evidence)
    valid = evidence_index(evidence)
    cited = []
    fields = [report.get("root_cause"), *report.get("causal_chain", []),
              *[x.get("event", "") for x in report.get("timeline", [])],
              report.get("approval_package", {}).get("impact_and_blast_radius", ""),
              report.get("approval_package", {}).get("recommended_remediation", "")]
    for value in fields + [report.get("supporting_citations", [])]:
        cited.extend(citation_ids(value))
    invalid = sorted(set(cited) - set(valid))
    missing_root = not citation_ids(report.get("root_cause"))
    historical_only = bool(cited) and all(classify_evidence(valid[x]["tool"]) == "HISTORICAL" for x in set(cited) if x in valid)
    proposed = report.get("approval_package", {}).get("proposed_changes") or {}
    proposed_file = proposed.get("target_file") if isinstance(proposed, dict) else None
    evidence_paths = " ".join(json.dumps(item.get("data", "")) for item in evidence if item.get("tool") in {"get_pipeline_config", "get_git_diff", "read_repo_file"})
    def path_variants(path: str) -> set[str]:
        normalized = str(path).replace("\\", "/").lstrip("./")
        variants = {normalized}
        if "/" in normalized:
            variants.add(normalized.split("/", 1)[1])
        return variants
    normalized_file = path_variants(proposed_file) if proposed_file else set()
    candidate_paths = re.findall(r'"(?:file|target_file)"\s*:\s*"([^"]+)"', evidence_paths)
    candidate_paths += re.findall(r"(?:^|[+\-]{3})\s*(?:a/|b/)?([^\s]+)", evidence_paths)
    evidence_variants = set().union(*(path_variants(path) for path in candidate_paths)) if candidate_paths else set()
    proposed_path_invalid = bool(normalized_file and not normalized_file.intersection(evidence_variants))
    quote_mismatch = []
    for claim in report.get("evidence_claims") or []:
        record = valid.get(claim.get("tool_call_id"))
        if not record:
            quote_mismatch.append(claim.get("tool_call_id"))
            continue
        excerpt = " ".join(str(claim.get("quoted_excerpt", "")).lower().split())
        content = " ".join(json.dumps(record.get("data", "")).lower().split())
        if excerpt not in content:
            quote_mismatch.append(claim.get("tool_call_id"))
    return {"valid": not invalid and not missing_root and not historical_only and not proposed_path_invalid and not quote_mismatch,
            "invalid_citations": invalid, "missing_root_citation": missing_root,
            "historical_only": historical_only, "proposed_path_invalid": proposed_path_invalid, "quote_mismatch": quote_mismatch,
            "evidence_classes": {k: classify_evidence(v["tool"]) for k, v in valid.items()}}

def detect_contradictions(evidence: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    current = [x for x in evidence if x.get("tool") != "search_past_incidents"]
    observations = []
    for item in current:
        data = item.get("data", [])
        values = data if isinstance(data, list) else [data]
        for value in values:
            if not isinstance(value, dict):
                continue
            text = str(value).lower()
            level = str(value.get("level", "")).upper()
            failure_text = re.sub(r"\b(?:0|zero|no)\s+errors?\b", "", text)
            failure = level in {"ERROR", "CRITICAL", "FATAL"} or bool(
                re.search(r"\b(?:failed|crashed|error|[1-9]\d*\s+errors?)\b", failure_text)
            )
            negated_completion = bool(re.search(r"not\s+completed|did\s+not\s+complete|incomplete|failed\s+to\s+complete|aborted", text))
            success = not negated_completion and (str(value.get("job_state", value.get("status", ""))).lower() in {"succeeded", "completed", "healthy", "recovered"}
                       or bool(re.search(r"\bcompleted\b|zero errors|baseline|recovered", text)))
            if failure or success:
                key = value.get("job") or value.get("job_id") or value.get("service") or "__default__"
                if key:
                    timestamp = value.get("timestamp", value.get("ts"))
                    try:
                        timestamp = datetime.fromisoformat(str(timestamp).replace("Z", "+00:00")) if timestamp else None
                    except ValueError:
                        timestamp = None
                    observations.append((str(key or "__default__"), item["tool_call_id"], failure, success, timestamp))
    groups = {}
    for observation in observations:
        groups.setdefault(observation[0], []).append(observation)
    findings = []
    for group in groups.values():
        failures = [x for x in group if x[2]]
        successes = [x for x in group if x[3]]
        pairs = [(failure, success) for failure in failures for success in successes
                 if failure[4] is None or success[4] is None or failure[4] == success[4]]
        if pairs:
            findings.append({"type": "conflicting_outcomes", "evidence_ids": sorted({x[1] for pair in pairs for x in pair}), "explanation": "Current evidence for the same job or service contains conflicting outcomes."})
    return findings

def calculate_confidence(report: Dict[str, Any], evidence: Iterable[Dict[str, Any]], contradictions=None) -> Dict[str, Any]:
    valid = evidence_index(evidence)
    cited = set(citation_ids(report.get("root_cause")) + citation_ids(report.get("causal_chain")) + report.get("supporting_citations", []))
    direct = sum(classify_evidence(valid[x]["tool"]) == "DIRECT" for x in cited if x in valid)
    supporting = sum(classify_evidence(valid[x]["tool"]) == "SUPPORTING" for x in cited if x in valid)
    historical = sum(classify_evidence(valid[x]["tool"]) == "HISTORICAL" for x in cited if x in valid)
    score = min(1.0, 0.35 + 0.18 * min(direct, 2) + 0.08 * min(supporting, 3) + 0.02 * min(historical, 2))
    reasons = [f"{direct} direct, {supporting} supporting, and {historical} historical evidence items cited."]
    if not direct: score -= 0.25; reasons.append("No direct evidence is cited.")
    if report.get("missing_evidence"): score -= min(0.20, 0.05 * len(report["missing_evidence"])); reasons.append("Missing evidence reduces certainty.")
    if contradictions: score -= 0.30; reasons.append(f"{len(contradictions)} contradiction(s) reduce certainty.")
    return {"confidence": round(max(0.0, min(1.0, score)), 3), "rationale": " ".join(reasons)}
