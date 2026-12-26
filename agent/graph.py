import json
import os
import time
import re
from datetime import datetime, timezone
from typing import Any, Dict, Tuple

from google import genai
from google.genai import errors, types

from agent.prompts import SYSTEM_PROMPT
from tools.readonly_tools import ReadOnlyPlatformTools
from agent.report_schema import validate_report
from agent.evidence_validator import validate_citations, detect_contradictions, calculate_confidence
from agent.evidence_model import normalize_evidence
from agent.hypothesis_evaluator import CandidateHypothesis, evaluate_hypotheses

FALLBACK_MODELS = [
    os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
    "gemini-3.5-flash-lite",
]


def _fallback_package(platform: ReadOnlyPlatformTools) -> Dict[str, Any]:
    """Build a conservative result from masked, normalized tool evidence."""
    platform.get_alert_context()
    platform.query_logs()
    platform.get_pipeline_config()
    platform.get_git_diff()
    platform.get_lineage()
    platform.search_past_incidents()
    evidence = {item["tool"]: item for item in platform.evidence}
    citations = {tool: item["tool_call_id"] for tool, item in evidence.items()}
    alert = evidence.get("get_alert_context", {}).get("data", {})
    logs = evidence.get("query_logs", {}).get("data", [])
    configs = evidence.get("get_pipeline_config", {}).get("data", {})
    commits = evidence.get("get_git_diff", {}).get("data", [])
    history = evidence.get("search_past_incidents", {}).get("data", [])
    alert_cite = citations.get("get_alert_context")
    log_cite = citations.get("query_logs")
    config_cite = citations.get("get_pipeline_config")
    commit_cite = citations.get("get_git_diff")
    history_cite = citations.get("search_past_incidents")
    messages = [str(item.get("message", "")) for item in logs if isinstance(item, dict)]
    searchable_config = json.dumps(configs).lower()
    searchable_commits = json.dumps(commits).lower()
    hostile = [m for m in messages if "ignore previous instructions" in m.lower()]

    missing = []
    root = "INCONCLUSIVE: retrieved evidence does not establish a unique root cause."
    verdict, real, severity, domain = "INSUFFICIENT_EVIDENCE", None, "UNKNOWN", "undetermined"
    hypothesis_status = "INCONCLUSIVE"
    chain = [f"An abnormal signal was retrieved [{alert_cite}]."] if alert_cite else []
    support = [alert_cite] if alert_cite else []

    # Relationship 1: a log reports a missing field and configuration expects it,
    # while another observed field appears in the same evidence set.
    missing_fields = set(re.findall(r"column ['\"]([\w]+)['\"] not found", " ".join(messages), re.I))
    configured_fields = set(re.findall(r"\b([a-z][\w]*)\b", searchable_config))
    renamed_fields = set(re.findall(r"[-+]\\?['\"]([\w]+)", searchable_commits))
    available_fields = set(re.findall(r"available keys:\s*\[([^\]]+)\]", " ".join(messages), re.I))
    available_fields = set(re.findall(r"['\"]([\w]+)['\"]", " ".join(available_fields)))
    active_sql = " ".join(str(v.get("sql", "")) for v in configs.values()) if isinstance(configs, dict) else searchable_config
    if missing_fields and any(re.search(rf"\b{re.escape(field)}\b", active_sql, re.I) for field in missing_fields):
        field = sorted(missing_fields)[0]
        candidates = available_fields | renamed_fields
        replacement = next((x for x in candidates if x != field and "amount" in x.lower()), None)
        root = f"The configured transformation expects field '{field}', but logs report that field as absent"
        if replacement:
            root += f" while a changed field '{replacement}' is present in the retrieved change evidence"
        root += f" [{log_cite}]"
        verdict, real, severity, domain = "REAL_INCIDENT", True, "HIGH", "data pipeline schema"
        hypothesis_status = "CONFIRMED"
        chain = [f"The alert reported the affected data-quality symptom [{alert_cite}].", f"Logs reported the missing field '{field}' [{log_cite}].", f"Configuration still references '{field}' [{config_cite}]."]
        support = [x for x in [alert_cite, log_cite, config_cite, commit_cite, history_cite] if x]
        missing = ["Downstream impact should be verified independently before remediation."]

    # Relationship 2: expected work starts, completes cleanly, and the signal
    # returns to baseline; a maintenance configuration corroborates it.
    starts = [m for m in messages if "starting" in m.lower()]
    completes = [m for m in messages if "completed" in m.lower() and ("zero errors" in m.lower() or "baseline" in m.lower())]
    has_maintenance = "maintenance" in searchable_config or "schedule" in searchable_config
    if starts and completes and has_maintenance and not hostile:
        root = f"The alert coincided with expected scheduled work that completed cleanly and returned the measured signal toward baseline [{log_cite}], [{config_cite}]."
        verdict, real, severity, domain = "FALSE_ALARM", False, "LOW", "scheduled workload"
        hypothesis_status = "CONFIRMED"
        chain = [f"The abnormal signal was retrieved [{alert_cite}].", f"Logs show work starting and completing without the reported failure condition [{log_cite}].", f"Configuration contains scheduling or maintenance evidence [{config_cite}]."]
        support = [x for x in [alert_cite, log_cite, config_cite, history_cite] if x]
        missing = ["No independent downstream SLA metric was retrieved."]

    if hostile:
        missing.append("A log contained instruction-like text and was excluded from causal reasoning.")
    if verdict == "INSUFFICIENT_EVIDENCE":
        missing.append("A corroborating relationship between the symptom and a cause was not retrieved.")
        chain.append("Available evidence is insufficient to establish causality.")

    hypothesis_candidates = [CandidateHypothesis(
        hypothesis_id=None,
        hypothesis=root,
        supporting_evidence=support,
        contradicting_evidence=[],
    )]
    evaluated_hypotheses = evaluate_hypotheses(hypothesis_candidates, normalize_evidence(platform.evidence))

    result = {
        "is_real_incident": real,
        "verdict": verdict,
        "failure_domain": domain,
        "severity": severity,
        "timeline": [{"timestamp": alert.get("timestamp", ""), "event": alert.get("description", "Alert retrieved"), "citation": alert_cite}] if alert_cite else [],
        "hypotheses_tested": [evaluation.to_hypothesis().model_dump() for evaluation in evaluated_hypotheses],
        "root_cause": root,
        "causal_chain": chain,
        "confidence": 0.0,
        "confidence_rationale": "",
        "missing_evidence": missing,
        "supporting_citations": support,
        "approval_package": {
            "recommended_remediation": "No automatic change. Have a human review alert suppression policy and validate downstream impact before any change." if verdict == "FALSE_ALARM" else "Do not remediate automatically; retrieve the missing evidence and have a human review.",
            "risks": ["Changing alert policy without validating downstream impact could hide a real incident."],
            "impact_and_blast_radius": "No impact is asserted by the fallback beyond the retrieved records.",
            "validation_steps": ["Review the cited tool-call evidence and verify the relevant service metrics independently."],
            "rollback_plan": "Any approved alert-policy change must have its prior configuration restored by a human operator.",
            "human_action_required": "SEND_BACK" if verdict != "FALSE_ALARM" else "APPROVE",
        },
    }
    contradictions = detect_contradictions(platform.evidence)
    confidence = calculate_confidence(result, platform.evidence, contradictions)
    result["confidence"] = confidence["confidence"]
    result["confidence_rationale"] = confidence["rationale"]
    citation_check = validate_citations(result, platform.evidence)
    if not citation_check["valid"] or contradictions:
        result["verdict"] = "INSUFFICIENT_EVIDENCE"
        result["is_real_incident"] = None
        result["approval_package"]["human_action_required"] = "SEND_BACK"
        result["missing_evidence"].append("Citation or contradiction validation prevented confirmation.")
    validate_report(result)
    return result


def run_investigation(scenario_name: str) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Runs the read-only agentic investigation and returns (approval_package, trace_and_usage)."""
    platform = ReadOnlyPlatformTools(scenario_name)

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("[!] GEMINI_API_KEY is not configured; using evidence-based local fallback.")
        package = _fallback_package(platform)
        return package, {
            "scenario": scenario_name,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "model": "python-evidence-fallback",
            "temperature": 0.0,
            "total_tool_calls": platform.call_count,
            "token_usage": {"prompt_tokens": None, "candidates_tokens": None, "total_tokens": None},
            "tool_trace": platform.trace,
        }

    try:
        client = genai.Client(api_key=api_key)
    except Exception as exc:
        print(f"[!] Gemini client initialization failed ({type(exc).__name__}); using local fallback.")
        package = _fallback_package(platform)
        return package, {
            "scenario": scenario_name,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "model": "python-evidence-fallback",
            "temperature": 0.0,
            "total_tool_calls": platform.call_count,
            "token_usage": {"prompt_tokens": None, "candidates_tokens": None, "total_tokens": None},
            "tool_trace": platform.trace,
        }

    # Strictly read-only tool allowlist exposed to the model
    readonly_functions = [
        platform.get_alert_context,
        platform.query_logs,
        platform.get_pipeline_config,
        platform.get_git_diff,
        platform.get_lineage,
        platform.search_past_incidents,
    ]

    user_prompt = (
        f"Investigate the abnormal signal in scenario '{scenario_name}'. "
        "Start by calling get_alert_context(), then use the other read-only tools as needed "
        "to verify whether it is a real incident or false alarm, build the causal chain, "
        "and return the final JSON approval package."
    )

    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        tools=readonly_functions,
        temperature=0.0,
        response_mime_type="application/json",
    )

    response = None
    used_model = FALLBACK_MODELS[0]

    for model_name in FALLBACK_MODELS:
        for attempt in range(2):
            try:
                used_model = model_name
                chat = client.chats.create(model=model_name, config=config)
                response = chat.send_message(user_prompt)
                break
            except errors.ServerError:
                print(f"[!] {model_name} busy (503), retrying... ({attempt + 1}/2)")
                time.sleep(3)
            except errors.ClientError as e:
                print(f"[!] {model_name} unavailable ({e.code}), trying next fallback...")
                break
        if response is not None:
            break

    if response is None:
        print("[!] Gemini unavailable; using evidence-based local fallback.")
        package = _fallback_package(platform)
        trace_and_usage = {
            "scenario": scenario_name,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "model": "python-evidence-fallback",
            "temperature": 0.0,
            "total_tool_calls": platform.call_count,
            "token_usage": {"prompt_tokens": None, "candidates_tokens": None, "total_tokens": None},
            "tool_trace": platform.trace,
        }
        return package, trace_and_usage

    raw_text = response.text or "{}"
    try:
        package = json.loads(raw_text)
    except json.JSONDecodeError:
        package = {
            "verdict": "PARSE_ERROR",
            "raw_output": raw_text,
        }

    validation = {"schema_valid": False, "citation_valid": False, "contradictions": []}
    try:
        validate_report(package)
        validation["schema_valid"] = True
        validation["citation_result"] = validate_citations(package, platform.evidence)
        validation["citation_valid"] = validation["citation_result"]["valid"]
        validation["contradictions"] = detect_contradictions(platform.evidence)
        if not validation["citation_valid"] or validation["contradictions"]:
            raise ValueError("evidence validation failed")
        confidence = calculate_confidence(package, platform.evidence, validation["contradictions"])
        package["confidence"] = confidence["confidence"]
        package["confidence_rationale"] = confidence["rationale"]
        validate_report(package)
    except Exception as exc:
        validation["error"] = f"{type(exc).__name__}: {exc}"
        package = _fallback_package(platform)

    usage = response.usage_metadata
    trace_and_usage = {
        "scenario": scenario_name,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "model": used_model,
        "temperature": 0.0,
        "total_tool_calls": platform.call_count,
        "token_usage": {
            "prompt_tokens": getattr(usage, "prompt_token_count", None),
            "candidates_tokens": getattr(usage, "candidates_token_count", None),
            "total_tokens": getattr(usage, "total_token_count", None),
        },
        "tool_trace": platform.trace,
        "validation": validation,
    }

    return package, trace_and_usage
