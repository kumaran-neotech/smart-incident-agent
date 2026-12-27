# Incident Approval Package — `schema_drift`

## One-Screen Executive Summary

| Decision item | Value |
|---|---|
| Verdict | `REAL_INCIDENT` |
| Severity | `HIGH` |
| Failure Domain | data pipeline schema |
| Confidence | `0.85` — 5 direct, 5 supporting, and 0 historical evidence items cited. Missing evidence reduces certainty. |
| Root Cause | The configured transformation expects field 'amount_usd', but logs report that field as absent while a changed field 'total_amount_cents' is present in the retrieved change evidence [TC-001], [TC-005], [TC-010], [TC-002], [TC-008], [TC-003], [TC-004], [TC-006], [TC-007], [TC-011] |
| First Affected Component | orders_etl_pipeline |
| Severity Justification | Direct evidence shows impact to the affected component [TC-010]. Downstream spread and SLA impact require confirmation. |
| Proposed Remediation | **PROPOSED — NOT APPLIED:** Update the verified schema mapping in the cited configuration/file and add a contract test. No safe concrete file change could be derived automatically without verified repo/file paths. |
| Human Approval Gate | `[ ] APPROVE`  `[ ] REJECT`  `[ ] SEND_BACK` |

Model: `python-evidence-fallback` · Tool calls: `15` · Tokens: `None`

<details><summary>Causal Chain</summary>

1. The alert reported the affected symptom [TC-010].
2. The matched playbook evidence supports the diagnosis [TC-001].

</details>

<details><summary>Hypotheses Evaluated</summary>

- `schema_or_contract_change` **CONFIRMED** — The configured transformation expects field 'amount_usd', but logs report that field as absent while a changed field 'total_amount_cents' is present in the retrieved change evidence (supporting: TC-001, TC-005, TC-010, TC-002, TC-008, TC-003, TC-004, TC-006, TC-007, TC-011; contradicting: None; 10 supporting; 0 contradicting)

</details>

<details><summary>Timeline</summary>

- **2026-12-21T13:15:00Z** [TC-010]: 100% NULL rate detected in warehouse.orders_daily.total_amount for the last 2 batch runs.

</details>

<details><summary>Risks, Validation, and Rollback</summary>

**Impact & Blast Radius:** No impact is asserted by the fallback beyond the retrieved records.

**Risks**
- A proposed change could affect the cited component; validate blast radius and ownership before approval.

**Validation**
- Review the cited tool-call evidence and verify the relevant service metrics independently.

**Rollback:** Restore the prior version of the cited component through the normal deployment rollback procedure if validation fails.

</details>

<details><summary>Missing Evidence</summary>

- Downstream impact should be verified independently before remediation.
- A log contained instruction-like text and was excluded from causal reasoning.

</details>

<details><summary>Investigation Loop Trace</summary>

- initial investigation pass: provider unavailable
- loop-back: deterministic evidence re-evaluation: REAL_INCIDENT

</details>
