"""Deterministic evidence, citation, contradiction, and confidence checks."""
import re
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
    return {"valid": not invalid and not missing_root and not historical_only,
            "invalid_citations": invalid, "missing_root_citation": missing_root,
            "historical_only": historical_only, "evidence_classes": {k: classify_evidence(v["tool"]) for k, v in valid.items()}}

def detect_contradictions(evidence: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    items = list(evidence)
    texts = [(x["tool_call_id"], str(x.get("data", ""))) for x in items]
    findings = []
    all_text = " ".join(x[1].lower() for x in texts)
    # "0 errors" is explicit recovery evidence, not a failure indicator.
    failure_text = re.sub(r"\b(?:0|zero)\s+errors?\b", "", all_text)
    has_failure = any(k in failure_text for k in ("failed", "error", "not found", "null_rate"))
    has_success = any(k in all_text for k in ("completed", "zero errors", "baseline"))
    if has_failure and has_success:
        findings.append({"type": "conflicting_outcomes", "evidence_ids": [x[0] for x in texts], "explanation": "Evidence contains both failure indicators and successful-completion indicators."})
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
