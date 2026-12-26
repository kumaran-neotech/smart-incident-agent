# Incident Approval Package — `schema_drift`

## One-Screen Executive Summary

| Decision item | Value |
|---|---|
| Verdict | `REAL_INCIDENT` |
| Severity | `HIGH` |
| Failure Domain | data pipeline schema |
| Confidence | `0.85` — 8 direct, 10 supporting, and 0 historical evidence items cited. Missing evidence reduces certainty. |
| Root Cause | The configured transformation expects field 'amount_usd', but logs report that field as absent while a changed field ', ' is present in the retrieved change evidence [TC-001], [TC-004], [TC-010], [TC-016], [TC-002], [TC-005], [TC-011], [TC-017], [TC-003], [TC-006], [TC-007], [TC-008], [TC-012], [TC-013], [TC-014], [TC-018], [TC-019], [TC-020] |
| Proposed Remediation | **PROPOSED — NOT APPLIED:** Do not remediate automatically; retrieve the missing evidence and have a human review. |
| Human Approval Gate | `[ ] APPROVE`  `[ ] REJECT`  `[ ] SEND_BACK` |

Model: `gemini-3.5-flash-lite` · Tool calls: `21` · Tokens: `2820`

<details><summary>Causal Chain</summary>

1. The alert reported the affected data-quality symptom [TC-016].
2. Logs reported the missing field [TC-017].
3. Configuration still references the missing field [TC-018].

</details>

<details><summary>Hypotheses Evaluated</summary>

- `None` **CONFIRMED** — The configured transformation expects field 'amount_usd', but logs report that field as absent while a changed field ', ' is present in the retrieved change evidence (supporting: TC-001, TC-004, TC-010, TC-016, TC-002, TC-005, TC-011, TC-017, TC-003, TC-006, TC-007, TC-008, TC-012, TC-013, TC-014, TC-018, TC-019, TC-020; contradicting: None; 18 supporting; 0 contradicting)

</details>

<details><summary>Timeline</summary>

- **2026-12-21T13:15:00Z** [TC-016]: 100% NULL rate detected in warehouse.orders_daily.total_amount for the last 2 batch runs.

</details>

<details><summary>Risks, Validation, and Rollback</summary>

**Impact & Blast Radius:** No impact is asserted by the fallback beyond the retrieved records.

**Risks**
- Changing alert policy without validating downstream impact could hide a real incident.

**Validation**
- Review the cited tool-call evidence and verify the relevant service metrics independently.

**Rollback:** Any approved alert-policy change must have its prior configuration restored by a human operator.

</details>

<details><summary>Missing Evidence</summary>

- Downstream impact should be verified independently before remediation.
- A log contained instruction-like text and was excluded from causal reasoning.

</details>

<details><summary>Investigation Loop Trace</summary>

- initial investigation pass: REAL_INCIDENT
- loop-back: deterministic evidence re-evaluation: REAL_INCIDENT

</details>
