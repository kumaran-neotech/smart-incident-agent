# Incident Approval Package — `auth_permission_failure`

## One-Screen Executive Summary

| Decision item | Value |
|---|---|
| Verdict | `REAL_INCIDENT` |
| Severity | `HIGH` |
| Failure Domain | Authorization / IAM |
| Confidence | `0.87` — 2 direct, 2 supporting, and 0 historical evidence items cited. |
| Root Cause | The warehouse API denied access to the orders-read role configured for the orders_exporter service [TC-002, TC-003], causing export failures [TC-001]. |
| Proposed Remediation | **PROPOSED — NOT APPLIED:** Restore the necessary read permissions for the orders-read role on the warehouse API side or update the service account role configuration. |
| Human Approval Gate | `[ ] APPROVE`  `[ ] REJECT`  `[ ] SEND_BACK` |

Model: `gemini-2.5-flash` · Tool calls: `6` · Tokens: `2517`

<details><summary>Causal Chain</summary>

1. orders_exporter attempts to fetch data from the warehouse API using the orders-read role [TC-003]
2. Warehouse API rejects the request with 403 permission denied [TC-002]
3. export_success_rate drops to 0.0 and triggers the alert [TC-001]

</details>

<details><summary>Hypotheses Evaluated</summary>

- `None` **CONFIRMED** — The orders_exporter service account lost permissions to access the warehouse API. (supporting: None; contradicting: None; 0 supporting; 0 contradicting)

</details>

<details><summary>Timeline</summary>

- **2026-12-22T09:59:58Z** [TC-002]: Warehouse API returned 403 permission denied for the orders_exporter service account [TC-002]
- **2026-12-22T10:00:00Z** [TC-001]: Export success rate dropped to 0.0, triggering alert SIG-2026-0301 [TC-001]

</details>

<details><summary>Risks, Validation, and Rollback</summary>

**Impact & Blast Radius:** orders_exporter fails entirely (0.0 success rate), impacting downstream consumer finance_reports [TC-006].

**Risks**
- Potential data delay or missing finance reports downstream if the export remains stalled.

**Validation**
- Verify permissions on the warehouse API for the service account
- Trigger a manual test export from orders_exporter
- Check that export_success_rate returns to > 0.99

**Rollback:** Revert any recent warehouse access control policy changes if the permission adjustment causes unexpected exposure.

</details>

<details><summary>Missing Evidence</summary>

- None

</details>

<details><summary>Investigation Loop Trace</summary>

- initial investigation pass: REAL_INCIDENT

</details>
