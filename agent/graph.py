import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, Tuple

from google import genai
from google.genai import types

from agent.prompts import SYSTEM_PROMPT
from tools.readonly_tools import ReadOnlyPlatformTools

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


def run_investigation(scenario_name: str) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Runs the read-only agentic investigation and returns (approval_package, trace_and_usage)."""
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    platform = ReadOnlyPlatformTools(scenario_name)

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

    chat = client.chats.create(
        model=MODEL_NAME,
        config=config,
    )
    response = chat.send_message(user_prompt)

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
        "model": MODEL_NAME,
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
