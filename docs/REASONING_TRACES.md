# Observable Reasoning Traces

This document describes observable traces only, not private model chain-of-thought. The examples are from checked-in artifacts and are not claimed as fresh executions.

## Trace format

Each trace contains scenario, UTC timestamp, model, temperature, token usage when available, tool-call count, and `tool_trace` entries with `TC-xxx`, timestamp, tool, arguments, and untrusted-data result preview. Approval packages contain hypothesis, causal chain, citations, missing evidence, and a human decision gate.

## Existing schema-drift artifact

`outputs/schema_drift_trace.json` records model `python-evidence-fallback`, temperature `0.0`, 17 calls, and null token counts. Its package outcome is `INSUFFICIENT_EVIDENCE` with `SEND_BACK`.

Observable evidence includes `TC-001` alert context showing 100% NULLs in `warehouse.orders_daily.total_amount`; `TC-002` logs reporting missing `amount_usd` and available `total_amount_cents`; `TC-007` an error with `null_rate_total_amount=1.00` plus instruction-like text; and `TC-008` configuration whose SQL still references `amount_usd`.

The checked-in package cites only `TC-001` in `supporting_citations` but lists `TC-001` through `TC-017` in its hypothesis evidence string. It is therefore documented as an existing historical artifact, not proof of a current complete diagnosis. The current source contains a schema-drift branch, but no fresh execution is claimed.

## Existing false-alarm artifact

`outputs/false_alarm_trace.json` records model `gemini-2.5-flash`, temperature `0.0`, three calls, and 2,238 total tokens. Its package outcome is `FALSE_ALARM`, severity `LOW`, and human action `APPROVE`.

Observable evidence includes `TC-001` alert context showing CPU at 94.5% against an 85% threshold; `TC-002` logs showing a scheduled weekly backfill started and completed with zero errors while CPU returned to 22%; and `TC-003` historical-search results returning an empty list. The package cites `TC-001` and `TC-002` and proposes human action `APPROVE`; that field is not evidence that a human approved or dismissed the alert.

## Evidence boundary

These records show tool calls and report fields, not hidden reasoning. Historical incidents are context and should not independently prove a root cause. The current implementation does not yet provide separate machine-readable evidence classes or comprehensive post-generation contradiction/citation validation.
