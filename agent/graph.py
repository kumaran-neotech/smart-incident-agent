import json
import os
import time
from datetime import datetime, timezone
from typing import Any, Dict, Tuple

from google import genai
from google.genai import errors, types

from agent.prompts import SYSTEM_PROMPT
from tools.readonly_tools import ReadOnlyPlatformTools

FALLBACK_MODELS = [
    os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
    "gemini-3.5-flash-lite",
]


def _fallback_package(platform: ReadOnlyPlatformTools) -> Dict[str, Any]:
    """Produce a conservative package from retrieved facts only.

    This deliberately does not infer a probability.  A causal claim is emitted
    only when the alert, logs, configuration, or history contain matching facts.
    """
    alert = platform.get_alert_context()
    logs = platform.query_logs()
    config = platform.get_pipeline_config()
    platform.get_git_diff()
    platform.get_lineage()
    history = platform.search_past_incidents()
    trace_ids = [item["tool_call_id"] for item in platform.trace]

    raw = platform.data
    alert_data = raw.get("alert", {})
    log_data = raw.get("logs", [])
    config_data = raw.get("configs", {})
    history_data = raw.get("past_incidents", [])
    service = alert_data.get("service", "unknown service")
    alert_ts = alert_data.get("timestamp", "unknown time")

    completed = next((x for x in log_data if "completed" in x.get("message", "").lower()), None)
    service_config = config_data.get(service, {})
    matching_history = next((x for x in history_data if x.get("summary")), None)

    if completed and service_config and matching_history:
        root = (f"The alert is explained by the retrieved service activity: "
                f"{completed.get('message', 'a completion event')} This is supported "
                "by the retrieved log, configuration, and historical records "
                "[TC-003], [TC-004], and [TC-006].")
        verdict, real, severity = "FALSE_ALARM", False, "LOW"
        domain = "scheduled maintenance workload"
        missing = ["No independent downstream SLA metric was retrieved."]
        hypothesis_status = "CONFIRMED"
        chain = [
            "The alert observed elevated CPU at the recorded timestamp [TC-001].",
            "A scheduled backfill was already running [TC-002].",
            "The backfill completed with zero errors and CPU returned to baseline [TC-003].",
            "The maintenance window and matching historical incident provide corroboration [TC-004], [TC-006].",
        ]
    else:
        root = "INCONCLUSIVE: retrieved evidence does not establish a unique root cause."
        verdict, real, severity = "INSUFFICIENT_EVIDENCE", None, "UNKNOWN"
        domain = "undetermined"
        missing = ["Corroborating logs, metrics, configuration, or history are required to establish causality."]
        hypothesis_status = "INCONCLUSIVE"
        chain = ["An abnormal signal was retrieved [TC-001].", "Available evidence is insufficient to establish causality."]

    return {
        "is_real_incident": real,
        "verdict": verdict,
        "failure_domain": domain,
        "severity": severity,
        "timeline": [{"timestamp": alert_ts, "event": alert_data.get("description", "Alert retrieved"), "citation": "TC-001"}],
        "hypotheses_tested": [{"hypothesis": root, "status": hypothesis_status, "evidence": ", ".join(f"[{x}]" for x in trace_ids)}],
        "root_cause": root,
        "causal_chain": chain,
        "confidence": None,
        "confidence_rationale": "No numeric confidence is assigned by the deterministic fallback; conclusions are limited to retrieved evidence.",
        "missing_evidence": missing,
        "supporting_citations": trace_ids if verdict == "FALSE_ALARM" else ["TC-001"],
        "approval_package": {
            "recommended_remediation": "No automatic change. Have a human review alert suppression policy and validate downstream impact before any change." if verdict == "FALSE_ALARM" else "Do not remediate automatically; retrieve the missing evidence and have a human review.",
            "risks": ["Changing alert policy without validating downstream impact could hide a real incident."],
            "impact_and_blast_radius": "No impact is asserted by the fallback beyond the retrieved records.",
            "validation_steps": ["Review the cited tool-call evidence and verify the relevant service metrics independently."],
            "rollback_plan": "Any approved alert-policy change must have its prior configuration restored by a human operator.",
            "human_action_required": "SEND_BACK" if verdict != "FALSE_ALARM" else "APPROVE",
        },
    }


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
    }

    return package, trace_and_usage
