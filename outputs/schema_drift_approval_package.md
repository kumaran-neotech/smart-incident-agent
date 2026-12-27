# Incident Approval Package — `schema_drift`

## One-Screen Executive Summary

| Decision item | Value |
|---|---|
| Verdict | `REAL_INCIDENT` |
| Severity | `HIGH` |
| Failure Domain | Data Pipeline / Schema Drift |
| Confidence | `0.87` — 2 direct, 2 supporting, and 0 historical evidence items cited. |
| Root Cause | An upstream schema change renamed column amount_usd to total_amount_cents [TC-003], causing the orders_etl_pipeline SQL SELECT statement to select a non-existent column, resulting in a 100% NULL rate for total_amount [TC-001]. |
| Proposed Remediation | **PROPOSED — NOT APPLIED:** Update the orders_etl_pipeline SQL transformation config from 'SELECT order_id, CAST(amount_usd AS FLOAT64) AS total_amount' to use 'total_amount_cents' divided appropriately or mapped to the correct data type, and trigger a backfill for the affected batches. |
| Human Approval Gate | `[ ] APPROVE`  `[ ] REJECT`  `[ ] SEND_BACK` |

Model: `gemini-2.5-flash` · Tool calls: `5` · Tokens: `2764`

<details><summary>Causal Chain</summary>

1. Upstream checkout-service renamed amount_usd to total_amount_cents [TC-003].
2. orders_etl_pipeline continued selecting the old column name amount_usd [TC-002].
3. All records written to warehouse.orders_daily.total_amount resulted in NULL values [TC-001].

</details>

<details><summary>Hypotheses Evaluated</summary>

- `None` **CONFIRMED** — Upstream schema change broke the ETL transformation mapping (supporting: None; contradicting: None; 0 supporting; 0 contradicting)

</details>

<details><summary>Timeline</summary>

- **2026-12-21T12:58:00Z** [TC-003]: Upstream checkout-service commit renamed field amount_usd to total_amount_cents
- **2026-12-21T13:12:15Z** [TC-004]: orders_etl_pipeline encountered a data quality error due to 100% null rate on total_amount
- **2026-12-21T13:15:00Z** [TC-001]: Alert SIG-2026-0142 fired as null rate for total_amount hit 100%

</details>

<details><summary>Risks, Validation, and Rollback</summary>

**Impact & Blast Radius:** All downstream financial dashboards and reporting relying on warehouse.orders_daily.total_amount are currently receiving null values.

**Risks**
- Incorrect handling of currency units (cents vs dollars) if division by 100 is omitted or applied twice.

**Validation**
- Run a dry-run test query on raw.orders_events with the updated SQL.
- Check that total_amount null rate drops to 0% after deployment.

**Rollback:** Revert the SQL configuration change in orders_etl_pipeline if upstream schema is reverted.

</details>

<details><summary>Missing Evidence</summary>

- None

</details>

<details><summary>Investigation Loop Trace</summary>

- initial investigation pass: REAL_INCIDENT

</details>
