# Incident Approval Package — `schema_drift`

## One-Screen Executive Summary

| Decision item | Value |
|---|---|
| Verdict | `REAL_INCIDENT` |
| Severity | `HIGH` |
| Failure Domain | data pipeline schema |
| Confidence | `0.85` — 4 direct, 6 supporting, and 0 historical evidence items cited. Missing evidence reduces certainty. |
| Root Cause | The configured transformation expects field 'amount_usd', but logs report that field as absent while a changed field 'total_amount_cents' is present in the retrieved change evidence [TC-001], [TC-007], [TC-002], [TC-008], [TC-003], [TC-004], [TC-005], [TC-009], [TC-010], [TC-011] |
| First Affected Component | orders_etl_pipeline |
| Severity Justification | Direct evidence shows impact to the affected component [TC-007]. Downstream spread and SLA impact require confirmation. |
| Proposed Remediation | **PROPOSED — NOT APPLIED:** Investigate and validate: The configured transformation expects field 'amount_usd', but logs report that field as absent while a changed field 'total_amount_cents' is present in the retrieved change evidence [TC-001], [TC-007], [TC-002], [TC-008], [TC-003], [TC-004], [TC-005], [TC-009], [TC-010], [TC-011] |
| Human Approval Gate | `[ ] APPROVE`  `[ ] REJECT`  `[ ] SEND_BACK` |

Model: `python-evidence-fallback` · Tool calls: `12` · Tokens: `None`

<details><summary>Causal Chain</summary>

1. The alert reported the affected symptom [TC-007].
2. The matched playbook evidence supports the diagnosis [TC-001].

</details>

<details><summary>Hypotheses Evaluated</summary>

- `schema_or_contract_change` **CONFIRMED** — The configured transformation expects field 'amount_usd', but logs report that field as absent while a changed field 'total_amount_cents' is present in the retrieved change evidence (supporting: TC-001, TC-007, TC-002, TC-008, TC-003, TC-004, TC-005, TC-009, TC-010, TC-011; contradicting: None; 10 supporting; 0 contradicting)

</details>

<details><summary>Timeline</summary>

- **2026-12-21T13:15:00Z** [TC-007]: 100% NULL rate detected in warehouse.orders_daily.total_amount for the last 2 batch runs.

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


## Proposed Change — PROPOSED — NOT APPLIED

**Repository:** `checkout-service`
**File:** `src/contracts/orders.py`

```diff
--- a/src/contracts/orders.py\n+++ b/src/contracts/orders.py\n@@\n+# PROPOSED — NOT APPLIED\n+# Validate and implement the cited remediation manually.\n
```

**Impacted components:** data pipeline schema