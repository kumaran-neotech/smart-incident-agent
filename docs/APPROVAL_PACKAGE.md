# Human-Review Incident Approval Package

This is a human-review template. The current implementation is strictly read-only: remediation is not automatically executed, configurations are not changed, and infrastructure is not modified.

## Incident summary

- Scenario / incident ID: `[identifier]`
- Alert signal, service, metric, value, threshold, timestamp: `[details]`
- Verdict: `REAL_INCIDENT | FALSE_ALARM | INSUFFICIENT_EVIDENCE`
- Severity: `LOW | MEDIUM | HIGH | CRITICAL | UNKNOWN`
- Failure domain: `[domain]`
- Model: `[Gemini model or python-evidence-fallback]`
- Tool calls: `[count]`

## Root-cause hypothesis

`[Hypothesis or explicit insufficient-evidence statement]`

Status: `CONFIRMED | REFUTED | INCONCLUSIVE`  
Confidence: `[genuine value, or None/N/A]`  
Rationale: `[evidence boundary]`

## Evidence and tool-call citations

Every factual claim should cite the actual producing call, such as `[TC-001]`.

| Evidence class | Tool call | Evidence | Decision relevance |
|---|---|---|---|
| Direct evidence | `[TC-xxx]` | `[alert/log/config fact]` | `[support or contradiction]` |
| Supporting evidence | `[TC-xxx]` | `[change/config/lineage fact]` | `[corroboration]` |
| Historical context | `[TC-xxx]` | `[past incident pattern]` | `[context only]` |

Historical evidence must not independently establish a root cause. Missing or contradictory direct evidence should result in `INSUFFICIENT_EVIDENCE`.

## Causal chain

1. `[Observed event] [TC-xxx]`
2. `[Evidence-backed relationship] [TC-xxx]`
3. `[Outcome or uncertainty] [TC-xxx]`

## Recommended remediation

`[Human-review recommendation only]`

The agent does not execute this recommendation. A human must validate the evidence and perform any approved change through authorized procedures.

## Risks

- `[Application risk]`
- `[Non-remediation risk]`
- `[Unknowns]`

## Impact and blast radius

`[Known impact only; do not infer unobserved impact]`

## Validation and rollback

- Validation: `[independent metric/log/downstream checks]`
- Rollback: `[prior-state restoration procedure, or no automatic change]`

## Human decision

- Decision: `APPROVE | REJECT | SEND_BACK`
- Reviewer: `[name]`
- Timestamp: `[timestamp]`
- Notes: `[notes]`

No human approval record is included in this repository. A package decision field is not evidence that approval or remediation occurred.
