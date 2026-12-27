# Incident Approval Package — `auth_permission_failure`

## One-Screen Executive Summary

| Decision item | Value |
|---|---|
| Verdict | `REAL_INCIDENT` |
| Severity | `HIGH` |
| Failure Domain | Authentication & Authorization |
| Confidence | `0.79` — 2 direct, 1 supporting, and 0 historical evidence items cited. |
| Root Cause | A recent IAM permission restriction commit (b7c31d2) removed write access from the orders_exporter service account, causing the warehouse API to return a 403 permission denied error [TC-002], [TC-003]. |
| Proposed Remediation | **PROPOSED — NOT APPLIED:** Revert commit b7c31d2 or restore the 'orders-read-write' IAM permissions for the orders_exporter service account. |
| Human Approval Gate | `[ ] APPROVE`  `[ ] REJECT`  `[ ] SEND_BACK` |

Model: `gemini-2.5-flash` · Tool calls: `4` · Tokens: `2596`

<details><summary>Causal Chain</summary>

1. An access review commit updated the exporter IAM role from orders-read-write to orders-read [TC-003].
2. The orders_exporter attempted to push/write data to the warehouse API [TC-002].
3. The warehouse API rejected the request with a 403 permission denied response [TC-002].
4. The export job failed completely, dropping export_success_rate to 0.0 [TC-001].

</details>

<details><summary>Hypotheses Evaluated</summary>

- `None` **CONFIRMED** — The export failure is caused by an IAM permission regression introduced during the recent access review commit. (supporting: None; contradicting: None; 0 supporting; 0 contradicting)

</details>

<details><summary>Timeline</summary>

- **2026-12-22T09:55:00Z** [TC-003]: Commit b7c31d2 restricted the exporter IAM role permissions from orders-read-write to orders-read [TC-003].
- **2026-12-22T09:59:58Z** [TC-002]: orders_exporter encountered a 403 permission denied error when attempting to export orders to the warehouse API [TC-002].
- **2026-12-22T10:00:00Z** [TC-001]: Alert triggered as export_success_rate dropped to 0.0 against a 0.99 threshold [TC-001].

</details>

<details><summary>Risks, Validation, and Rollback</summary>

**Impact & Blast Radius:** Affects all orders export operations and downstream analytics ingestion until resolved.

**Risks**
- Restoring write access might temporarily override intended compliance posture if write permissions were intentionally removed, requiring security review.

**Validation**
- Verify IAM role configuration includes write permissions for orders_exporter.
- Trigger a manual test export and confirm 200/success response in logs.
- Confirm export_success_rate metric returns to >= 0.99.

**Rollback:** If remediation causes unexpected security compliance violations, re-apply the restricted IAM role and coordinate with security to provision a dedicated write-enabled service role.

</details>

<details><summary>Missing Evidence</summary>

- None

</details>

<details><summary>Investigation Loop Trace</summary>

- initial investigation pass: REAL_INCIDENT

</details>
