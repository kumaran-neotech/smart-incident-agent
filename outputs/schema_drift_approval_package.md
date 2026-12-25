# Incident Approval Package — `schema_drift`

- **Verdict:** `REAL_INCIDENT`
- **Severity:** `HIGH`
- **Failure Domain:** data pipeline schema
- **Confidence:** 0.79 — 2 direct, 2 supporting, and 1 historical evidence items cited. Missing evidence reduces certainty.
- **Model / Tool Calls / Tokens:** `python-evidence-fallback` | `19` calls | `None` tokens

## Root Cause
The configured transformation expects field 'amount_usd', but logs report that field as absent while a changed field 'total_amount_cents' is present in the retrieved change evidence [TC-015]

## Causal Chain
1. The alert reported the affected data-quality symptom [TC-014].
2. Logs reported the missing field 'amount_usd' [TC-015].
3. Configuration still references 'amount_usd' [TC-016].

## Timeline
- **2026-12-21T13:15:00Z** [TC-014]: 100% NULL rate detected in warehouse.orders_daily.total_amount for the last 2 batch runs.

## Supporting Citations
`TC-014`, `TC-015`, `TC-016`, `TC-017`, `TC-019`

## Missing Evidence
- Downstream impact should be verified independently before remediation.
- A log contained instruction-like text and was excluded from causal reasoning.

---
## Recommended Remediation (Human Approval Required)
Do not remediate automatically; retrieve the missing evidence and have a human review.

**Impact & Blast Radius:** No impact is asserted by the fallback beyond the retrieved records.

### Risks
- Changing alert policy without validating downstream impact could hide a real incident.

### Validation Steps
- Review the cited tool-call evidence and verify the relevant service metrics independently.

### Rollback Plan
Any approved alert-policy change must have its prior configuration restored by a human operator.

> **Decision Gate:** `SEND_BACK`
