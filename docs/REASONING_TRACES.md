# Observable Reasoning Traces

This document describes observable traces only, not private model chain-of-thought. The checked-in traces record read-only tool calls, masked evidence previews, validation, and approval-package fields.

## Trace format

Each trace contains scenario, UTC timestamp, model, temperature, token usage, tool-call count, and `tool_trace` entries with `TC-xxx`, timestamp, tool, arguments, and masked result previews.

| Scenario | Tool calls | Tokens | Temperature |
|---|---:|---:|---:|
| schema_drift | 5 | 2,764 | 0.0 |
| false_alarm | 4 | 2,520 | 0.0 |
| auth_permission_failure | 4 | 2,596 | 0.0 |
| api_rate_limit_injection | 11 | 2,519 | 0.0 |

## Evidence boundary

These records show tool calls and report fields, not hidden reasoning. Historical incidents are context and should not independently prove a root cause. Proposed changes remain explicitly `PROPOSED — NOT APPLIED` pending human review.
