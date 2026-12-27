# Incident Approval Package — `auth_permission_failure`

## One-Screen Executive Summary

| Decision item | Value |
|---|---|
| Verdict | `REAL_INCIDENT` |
| Severity | `HIGH` |
| Failure Domain | IAM / Authorization |
| Confidence | `1.0` — Direct evidence from the commit diff showing the IAM restriction [TC-010] perfectly aligns with the 403 permission denied log [TC-008] and the alert signal [TC-007]. |
| Root Cause | A recent platform IAM permission update restricted the service account role from orders-read-write to orders-read [TC-010], causing the warehouse API to return a 403 permission denied error [TC-008] and dropping the export success rate to 0.0 [TC-007]. |
| First Affected Component | orders_exporter |
| Severity Justification | Export success rate dropped to 0.0% against a threshold of 99% [TC-007], completely halting orders export operations and downstream data flows. |
| Proposed Remediation | **PROPOSED — NOT APPLIED:** Revert the IAM role restriction or restore appropriate permissions (orders-read-write) for the orders_exporter service account. |
| Human Approval Gate | `[ ] APPROVE`  `[ ] REJECT`  `[ ] SEND_BACK` |

Model: `gemini-3.5-flash-lite` · Tool calls: `13` · Tokens: `3497`

<details><summary>Causal Chain</summary>

1. Platform IAM role for orders_exporter was modified from orders-read-write to orders-read [TC-010].
2. orders_exporter attempted to export orders to the warehouse API using the restricted service account [TC-008].
3. Warehouse API rejected the request with 403 permission denied [TC-008].
4. Export success rate dropped to 0.0, violating the 0.99 threshold [TC-007].

</details>

<details><summary>Hypotheses Evaluated</summary>

- `None` **CONFIRMED** — The export failure is caused by an IAM permission restriction removing necessary write/access rights on the warehouse API. (supporting: None; contradicting: None; 0 supporting; 0 contradicting)

</details>

<details><summary>Timeline</summary>

- **2026-12-22T09:55:00Z** [TC-010]: An IAM commit restricted the orders exporter role permissions from orders-read-write to orders-read [TC-010].
- **2026-12-22T09:59:58Z** [TC-008]: Warehouse API returned 403 permission denied for the orders exporter service account [TC-008].
- **2026-12-22T10:00:00Z** [TC-007]: Orders export success rate dropped to 0.0, triggering alert SIG-2026-0301 [TC-007].

</details>

<details><summary>Risks, Validation, and Rollback</summary>

**Impact & Blast Radius:** All orders exports are completely blocked (success rate 0.0), halting downstream reporting and data pipelines depending on the orders_exporter service.

**Risks**
- Restoring overly broad permissions might reintroduce security compliance findings if the access review was intentional.

**Validation**
- Verify that the warehouse API returns 200 OK for exporter requests after IAM fix.
- Check that export_success_rate returns to >= 0.99.

**Rollback:** If the permission update causes unforeseen security issues, re-apply the restriction after determining the exact missing privilege required specifically for the export function.

</details>

<details><summary>Missing Evidence</summary>

- None

</details>

<details><summary>Investigation Loop Trace</summary>

- initial investigation pass: REAL_INCIDENT

</details>
