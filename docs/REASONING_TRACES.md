# Observable Reasoning Traces

This document describes observable traces only, not private model chain-of-thought. The checked-in traces record read-only tool calls, masked evidence previews, validation, and approval-package fields.

## Trace format

Each trace contains scenario, UTC timestamp, model, temperature, token usage, tool-call count, and `tool_trace` entries with `TC-xxx`, timestamp, tool, arguments, and masked result previews. The four saved artifacts are deterministic Python fallback traces; none is a live Gemini trace.

| Scenario | Tool calls | Tokens | Temperature |
|---|---:|---:|---:|
| schema_drift | 12 | unavailable | 0.0 |
| false_alarm | 10 | unavailable | 0.0 |
| auth_permission_failure | 11 | unavailable | 0.0 |
| api_rate_limit_injection | 15 | unavailable | 0.0 |

## Evidence boundary

These records show tool calls and report fields, not hidden reasoning. Historical incidents are context and should not independently prove a root cause. Proposed changes remain explicitly `PROPOSED — NOT APPLIED` pending human review.
