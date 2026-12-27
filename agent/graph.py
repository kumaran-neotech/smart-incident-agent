import json
import os
import time
import hashlib
from datetime import datetime, timezone
from typing import Any, Dict, Tuple

from google import genai
from google.genai import errors, types

from agent.prompts import SYSTEM_PROMPT
from tools.readonly_tools import ReadOnlyPlatformTools
from agent.report_schema import validate_report
from agent.evidence_validator import validate_citations, detect_contradictions, calculate_confidence
from agent.evidence_model import normalize_evidence
from agent.hypothesis_evaluator import evaluate_hypotheses
from agent.playbooks import default_registry

def group_related_alerts(alerts: list[dict]) -> list[dict]:
    if not alerts:
        return []
    grouped = [{"grouped_alerts": alerts, "service": alerts[0].get("service"), "timestamp": alerts[0].get("timestamp")}]
    return grouped

FALLBACK_MODELS = [
    os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
    os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite"),
]

def append_decision_audit(scenario: str, decision: str, reviewer: str = "", feedback: str = "", package: dict | None = None) -> None:
    record = {"timestamp": datetime.now(timezone.utc).isoformat(), "scenario": scenario, "decision": decision, "reviewer": reviewer, "feedback": feedback, "report_hash": hashlib.sha256(json.dumps(package or {}, sort_keys=True).encode()).hexdigest(), "verdict": (package or {}).get("verdict")}
    path = os.path.join("outputs", "decision_audit.jsonl")
    os.makedirs("outputs", exist_ok=True)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")


def _hypotheses_trace(package: Dict[str, Any]) -> list[Dict[str, Any]]:
    trace = []
    for hypothesis in package.get("hypotheses_tested", []):
        supporting = hypothesis.get("supporting_evidence", [])
        contradicting = hypothesis.get("contradicting_evidence", [])
        trace.append({
            "hypothesis_id": hypothesis.get("hypothesis_id"),
            "hypothesis": hypothesis.get("hypothesis", ""),
            "status": hypothesis.get("status"),
            "supporting_evidence": supporting,
            "contradicting_evidence": contradicting,
            "evidence_summary": f"{len(supporting)} supporting; {len(contradicting)} contradicting",
        })
    return trace


def _trace_payload(scenario: str, model: str, platform: ReadOnlyPlatformTools,
                   package: Dict[str, Any], token_usage: Dict[str, Any] | None = None,
                   loops: list[Dict[str, Any]] | None = None) -> Dict[str, Any]:
    return {
        "scenario": scenario,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "model": model,
        "temperature": 0.0,
        "total_tool_calls": getattr(platform, "call_count", len(getattr(platform, "trace", []))),
        "token_usage": token_usage or {"prompt_tokens": None, "candidates_tokens": None, "total_tokens": None},
        "tool_trace": platform.trace,
        "evidence": platform.evidence,
        "investigation_loops": loops or [{"step": "initial investigation pass", "outcome": package.get("verdict")}],
        "hypotheses_trace": _hypotheses_trace(package),
        "security_events": getattr(platform, "security_events", []),
        "fallback_used": model == "python-evidence-fallback",
        "attempted_model": model if model == "python-evidence-fallback" else None,
    }


def _fallback_package(platform: ReadOnlyPlatformTools) -> Dict[str, Any]:
    """Build a conservative result from masked, normalized tool evidence."""
    collected = {item.get("tool") for item in platform.evidence}
    for tool_name in ("get_alert_context", "query_logs", "get_pipeline_config", "get_git_diff", "get_lineage", "search_past_incidents", "get_metrics", "get_run_history", "get_data_sample"):
        if tool_name not in collected:
            getattr(platform, tool_name)()
            collected.add(tool_name)
    evidence = {item["tool"]: item for item in platform.evidence}
    citations = {tool: item["tool_call_id"] for tool, item in evidence.items()}
    alert = evidence.get("get_alert_context", {}).get("data", {})
    logs = evidence.get("query_logs", {}).get("data", [])
    configs = evidence.get("get_pipeline_config", {}).get("data", {})
    commits = evidence.get("get_git_diff", {}).get("data", [])
    alert_cite = citations.get("get_alert_context")
    log_cite = citations.get("query_logs")
    config_cite = citations.get("get_pipeline_config")
    commit_cite = citations.get("get_git_diff")
    history_cite = citations.get("search_past_incidents")
    messages = [str(item.get("message", "")) for item in logs if isinstance(item, dict)]
    searchable_config = json.dumps(configs).lower()
    config_repo = configs.get("repo") if isinstance(configs, dict) else None
    config_file = configs.get("file") if isinstance(configs, dict) else None
    if isinstance(configs, dict) and len(configs) == 1:
        only_value = next(iter(configs.values()))
        if isinstance(only_value, dict):
            config_repo = only_value.get("repo", config_repo)
            config_file = only_value.get("file", config_file)
    hostile = [m for m in messages if "ignore previous instructions" in m.lower()]

    missing = []
    root = "INCONCLUSIVE: retrieved evidence does not establish a unique root cause."
    verdict, real, severity, domain = "INSUFFICIENT_EVIDENCE", None, "UNKNOWN", "undetermined"
    chain = [f"An abnormal signal was retrieved [{alert_cite}]."] if alert_cite else []
    support = [alert_cite] if alert_cite else []

    normalized_evidence = normalize_evidence(platform.evidence)
    candidates = default_registry().evaluate_all(normalized_evidence)
    evaluated = evaluate_hypotheses(candidates, normalized_evidence)
    selected = next((item for item in evaluated if item.status == "CONFIRMED"), evaluated[0])
    matched_playbook = default_registry().get(selected.hypothesis_id or "")
    # Hostile log content is excluded from playbook matching by the signal
    # patterns; it should not suppress an independently corroborated diagnosis.
    # It does, however, prevent the scheduled/false-alarm interpretation below.
    if selected.status == "CONFIRMED" and selected.hypothesis_id != "H-GENERIC":
        support = selected.supporting_evidence
        root = selected.hypothesis + (" " + ", ".join(f"[{evidence_id}]" for evidence_id in support) if support else "")
        if "scheduled" in selected.hypothesis.lower() and not hostile:
            verdict, real, severity, domain = "FALSE_ALARM", False, "LOW", "scheduled workload"
            chain = [f"The abnormal signal was retrieved [{alert_cite}].", f"Logs show work starting and completing without the reported failure condition [{log_cite}].", f"Configuration contains scheduling or maintenance evidence [{config_cite}]."]
            missing = ["No independent downstream SLA metric was retrieved."]
        else:
            verdict, real = "REAL_INCIDENT", True
            severity = matched_playbook.default_severity if matched_playbook else "HIGH"
            domain = matched_playbook.domain if matched_playbook else "undetermined"
            chain = [f"The alert reported the affected symptom [{alert_cite}].", f"The matched playbook evidence supports the diagnosis [{support[0]}]."]
            missing = ["Downstream impact should be verified independently before remediation."]
    else:
        support = selected.supporting_evidence
        lineage = evidence.get("get_lineage", {}).get("data", {})
        chain.extend([f"No registered failure class was confirmed; upstream/downstream lineage was checked: {json.dumps(lineage)} [{citations.get('get_lineage', '')}].", "Timing correlation should be checked between the alert, recent commits, and recent job runs."])
        missing.extend(["Metrics and run history were not sufficient to confirm a failure class.", "Next checks: query get_metrics(), get_run_history(), and read the relevant upstream repo file."])

    if hostile:
        missing.append("A log contained instruction-like text and was excluded from causal reasoning.")
    if verdict == "INSUFFICIENT_EVIDENCE":
        missing.append("A corroborating relationship between the symptom and a cause was not retrieved.")
        chain.append("Available evidence is insufficient to establish causality.")

    result = {
        "is_real_incident": real,
        "verdict": verdict,
        "failure_domain": domain,
        "severity": severity,
        "timeline": [{"timestamp": alert.get("timestamp", ""), "event": alert.get("description", "Alert retrieved"), "citation": alert_cite}] if alert_cite else [],
        "hypotheses_tested": [evaluation.to_hypothesis().model_dump() for evaluation in evaluated],
        "root_cause": root,
        "causal_chain": chain,
        "confidence": 0.0,
        "confidence_rationale": "",
        "missing_evidence": missing,
        "supporting_citations": support,
        "first_affected_component": alert.get("service") or domain,
        "severity_justification": f"Direct evidence shows impact to the affected component [{alert_cite}]. Downstream spread and SLA impact require confirmation." if alert_cite else "Severity is based on available evidence; downstream spread requires confirmation.",
        "grouped_alerts": group_related_alerts(alert.get("alerts", [])) if isinstance(alert, dict) and alert.get("alerts") else [],
        "approval_package": {
            "recommended_remediation": (matched_playbook.build_remediation(verdict, root, support)["recommendation"] if matched_playbook else "Do not remediate automatically; retrieve the missing evidence and have a human review."),
            "risks": ["A proposed change could affect the cited component; validate blast radius and ownership before approval."],
            "impact_and_blast_radius": "No impact is asserted by the fallback beyond the retrieved records.",
            "validation_steps": ["Review the cited tool-call evidence and verify the relevant service metrics independently."],
            "rollback_plan": "Restore the prior version of the cited component through the normal deployment rollback procedure if validation fails.",
            "human_action_required": "SEND_BACK" if verdict != "FALSE_ALARM" else "APPROVE",
        },
    }
    if verdict == "REAL_INCIDENT" and config_repo and config_file:
        result["approval_package"]["proposed_changes"] = {
            "target_repo": config_repo,
            "target_file": config_file,
            "proposed_diff": f"--- a/{config_file}\\n+++ b/{config_file}\\n@@\\n+# PROPOSED — NOT APPLIED\\n+# Validate and implement the cited remediation manually.\\n",
            "impacted_components": [domain],
        }
    elif verdict == "REAL_INCIDENT":
        result["approval_package"]["recommended_remediation"] += " No safe concrete file change could be derived automatically without verified repo/file paths."
    if verdict == "FALSE_ALARM":
        result["approval_package"]["proposed_changes"] = None
        result["approval_package"]["recommended_remediation"] = "No change needed; recovery evidence supports alert closure after human review."
    # Optional diagnostics (metrics, run history, samples) inform the report but
    # must not turn a corroborated incident into a contradiction solely because
    # a run-history row has a different lifecycle outcome.
    contradiction_evidence = [item for item in platform.evidence if item.get("tool") not in {"get_metrics", "get_run_history", "get_data_sample"}]
    contradictions = detect_contradictions(contradiction_evidence)
    metrics_record = evidence.get("get_metrics", {}).get("data")
    if verdict == "FALSE_ALARM" and metrics_record and metrics_record.get("available"):
        metric_items = metrics_record.get("items", [])
        recovered = any(isinstance(item, dict) and (item.get("recovered") is True or str(item.get("status", "")).lower() in {"healthy", "normal", "baseline"}) for item in metric_items)
        if not recovered:
            result["verdict"] = "INSUFFICIENT_EVIDENCE"
            result["is_real_incident"] = None
            result["missing_evidence"].append("Metrics did not confirm recovery.")
    confidence = calculate_confidence(result, platform.evidence, contradictions)
    result["confidence"] = confidence["confidence"]
    result["confidence_rationale"] = confidence["rationale"]
    citation_check = validate_citations(result, platform.evidence)
    if not citation_check["valid"] or contradictions:
        result["verdict"] = "INSUFFICIENT_EVIDENCE"
        result["is_real_incident"] = None
        result["approval_package"]["human_action_required"] = "SEND_BACK"
        result["missing_evidence"].append("Citation or contradiction validation prevented confirmation.")
    if citation_check.get("quote_mismatch"):
        result["missing_evidence"].append("quote_mismatch: quoted evidence claims did not appear in masked tool output.")
    validate_report(result)
    return result


def run_investigation(scenario_name: str, reviewer_feedback: str | None = None, max_tool_calls: int | None = None, timeout_seconds: float | None = None, seed: int = 0) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Runs the read-only agentic investigation and returns (approval_package, trace_and_usage)."""
    started = time.monotonic()
    try:
        platform = ReadOnlyPlatformTools(scenario_name, max_tool_calls=max_tool_calls, timeout_seconds=timeout_seconds)
    except TypeError:
        platform = ReadOnlyPlatformTools(scenario_name, max_tool_calls=max_tool_calls)
    if reviewer_feedback:
        platform.get_lineage()
        platform.query_logs()
        platform.get_metrics()
        platform.get_run_history()

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("[!] GEMINI_API_KEY is not configured; using evidence-based local fallback.")
        package = _fallback_package(platform)
        trace = _trace_payload(scenario_name, "python-evidence-fallback", platform, package)
        trace.update({"max_tool_calls": max_tool_calls, "timeout_seconds": timeout_seconds, "seed": seed, "elapsed_seconds": round(time.monotonic() - started, 3)})
        if reviewer_feedback:
            trace["investigation_loops"].append({"step": "send_back", "outcome": reviewer_feedback})
        return package, trace

    try:
        client = genai.Client(api_key=api_key)
    except Exception as exc:
        print(f"[!] Gemini client initialization failed ({type(exc).__name__}); using local fallback.")
        package = _fallback_package(platform)
        trace = _trace_payload(scenario_name, "python-evidence-fallback", platform, package)
        trace.update({"max_tool_calls": max_tool_calls, "timeout_seconds": timeout_seconds, "seed": seed, "elapsed_seconds": round(time.monotonic() - started, 3)})
        if reviewer_feedback:
            trace["investigation_loops"].append({"step": "send_back", "outcome": reviewer_feedback})
        return package, trace

    # Strictly read-only tool allowlist exposed to the model
    readonly_functions = [
        platform.get_alert_context,
        platform.query_logs,
        platform.get_pipeline_config,
        platform.get_git_diff,
        platform.get_lineage,
        platform.search_past_incidents,
        platform.get_metrics,
        platform.get_run_history,
        platform.get_data_sample,
        platform.read_repo_file,
    ]

    user_prompt = (
        "Investigate the abnormal signal supplied by the alert context. "
        "Start by calling get_alert_context(), then use the other read-only tools as needed "
        "to verify whether it is a real incident or false alarm, build the causal chain, "
        "and return the final JSON approval package."
    )
    if reviewer_feedback:
        user_prompt += f" Reviewer SEND_BACK feedback to address in this pass: {reviewer_feedback}"

    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        tools=readonly_functions,
        temperature=0.0,
        response_mime_type="application/json",
    )

    response = None
    used_model = FALLBACK_MODELS[0]
    responses = []

    for model_name in FALLBACK_MODELS:
        for attempt in range(2):
            try:
                used_model = model_name
                chat = client.chats.create(model=model_name, config=config)
                response = chat.send_message(user_prompt)
                responses.append(response)
                break
            except errors.ServerError:
                print(f"[!] {model_name} busy (503), retrying... ({attempt + 1}/2)")
                time.sleep(3)
            except errors.ClientError as e:
                print(f"[!] {model_name} unavailable ({e.code}), trying next fallback...")
                break
            except Exception as exc:
                print(f"[!] {model_name} connection failed ({type(exc).__name__}); using local fallback.")
                response = None
                break
        if response is not None:
            break

    if response is None:
        print("[!] Gemini unavailable; using evidence-based local fallback.")
        package = _fallback_package(platform)
        trace_and_usage = _trace_payload(
            scenario_name, "python-evidence-fallback", platform, package,
            loops=[{"step": "initial investigation pass", "outcome": "provider unavailable"},
                   {"step": "loop-back: deterministic evidence re-evaluation", "outcome": package.get("verdict")}],
        )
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
    fallback_used = False
    for correction_attempt in range(2):
        try:
            validate_report(package)
            validation["schema_valid"] = True
            validation["citation_result"] = validate_citations(package, platform.evidence)
            validation["citation_valid"] = validation["citation_result"]["valid"]
            validation["contradictions"] = detect_contradictions(platform.evidence)
            if not validation["citation_valid"] or validation["contradictions"]:
                error = "evidence validation failed"
                if validation["citation_result"].get("proposed_path_invalid"):
                    error = "proposed_changes.target_file must match a real file path from get_pipeline_config, get_git_diff, or read_repo_file, or be omitted"
                elif validation["citation_result"].get("quote_mismatch"):
                    error = "quote_mismatch: each quoted_excerpt must appear in the masked content of its cited tool call"
                raise ValueError(error)
            confidence = calculate_confidence(package, platform.evidence, validation["contradictions"])
            package["confidence"] = confidence["confidence"]
            package["confidence_rationale"] = confidence["rationale"]
            validate_report(package)
            break
        except Exception as exc:
            validation["error"] = f"{type(exc).__name__}: {exc}"
            only_bad_paths = (validation.get("citation_result", {}).get("proposed_path_invalid")
                              and not validation.get("contradictions")
                              and not validation.get("citation_result", {}).get("quote_mismatch")
                              and validation.get("schema_valid") and validation.get("citation_valid") is False)
            if only_bad_paths and isinstance(package.get("approval_package"), dict):
                package["approval_package"].pop("proposed_changes", None)
                validation["rejected_proposed_paths"] = True
                validation["citation_valid"] = True
                validate_report(package)
                break
            if correction_attempt == 0:
                try:
                    response = chat.send_message(f"Validation failed: {validation['error']}. Return corrected JSON only.")
                    responses.append(response)
                    package = json.loads(response.text or "{}")
                    continue
                except json.JSONDecodeError:
                    pass
                except Exception as retry_exc:
                    validation["error"] = f"{type(retry_exc).__name__}: {retry_exc}"
            package = _fallback_package(platform)
            fallback_used = True
            break

    usage_totals = {"prompt_tokens": 0, "candidates_tokens": 0, "total_tokens": 0}
    for response_item in responses:
        usage_item = getattr(response_item, "usage_metadata", None)
        if usage_item:
            usage_totals["prompt_tokens"] += getattr(usage_item, "prompt_token_count", 0) or 0
            usage_totals["candidates_tokens"] += getattr(usage_item, "candidates_token_count", 0) or 0
            usage_totals["total_tokens"] += getattr(usage_item, "total_token_count", 0) or 0
    trace_and_usage = {
        "scenario": scenario_name,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "model": "python-evidence-fallback" if fallback_used else used_model,
        "attempted_model": used_model if fallback_used else None,
        "fallback_used": fallback_used,
        "temperature": 0.0,
        "total_tool_calls": getattr(platform, "call_count", len(getattr(platform, "trace", []))),
        "token_usage": {
            "prompt_tokens": usage_totals["prompt_tokens"],
            "candidates_tokens": usage_totals["candidates_tokens"],
            "total_tokens": usage_totals["total_tokens"],
        },
        "tool_trace": platform.trace,
        "evidence": platform.evidence,
        "validation": validation,
        "investigation_loops": ([{"step": "initial investigation pass", "outcome": package.get("verdict")}]
                                + ([{"step": "send_back", "outcome": reviewer_feedback}] if reviewer_feedback else [])
                                + ([{"step": "loop-back: deterministic evidence re-evaluation", "outcome": package.get("verdict")}]
                                   if not validation["citation_valid"] or validation["contradictions"] else [])),
        "hypotheses_trace": _hypotheses_trace(package),
        "security_events": getattr(platform, "security_events", []),
        "max_tool_calls": max_tool_calls,
        "timeout_seconds": timeout_seconds,
        "seed": seed,
        "elapsed_seconds": round(time.monotonic() - started, 3),
    }

    return package, trace_and_usage
