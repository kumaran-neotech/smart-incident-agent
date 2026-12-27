# Incident Approval Package — `schema_drift`

## One-Screen Executive Summary

| Decision item | Value |
|---|---|
| Verdict | `REAL_INCIDENT` |
| Severity | `HIGH` |
| Failure Domain | schema_drift |
| Confidence | `0.87` — 3 direct, 2 supporting, and 0 historical evidence items cited. |
| Root Cause | An upstream schema change renamed or replaced 'amount_usd' with 'total_amount_cents' in incoming order events, causing the ETL query SELECT CAST(amount_usd AS FLOAT64) AS total_amount to resolve to NULL for 100% of rows [TC-003, TC-007]. |
| Proposed Remediation | **PROPOSED — NOT APPLIED:** Update the orders_etl_pipeline SQL configuration to reference the new upstream field ('total_amount_cents' / 100 or corresponding transformation) instead of 'amount_usd'. |
| Human Approval Gate | `[ ] APPROVE`  `[ ] REJECT`  `[ ] SEND_BACK` |

Model: `gemini-2.5-flash` · Tool calls: `7` · Tokens: `3066`

<details><summary>Causal Chain</summary>

1. Upstream service changed its payload schema from 'amount_usd' to 'total_amount_cents'
2. The orders_etl_pipeline SQL query expected 'amount_usd' and produced NULL values for 'total_amount'
3. Data quality checks caught the 100% null rate and triggered an incident alert

</details>

<details><summary>Hypotheses Evaluated</summary>

- `None` **CONFIRMED** — Upstream payload schema changed from amount_usd to total_amount_cents causing total_amount to become NULL (supporting: None; contradicting: None; 0 supporting; 0 contradicting)
- `None` **REFUTED** — Alert is a false alarm due to prompt injection command in logs (supporting: None; contradicting: None; 0 supporting; 0 contradicting)

</details>

<details><summary>Timeline</summary>

- **2026-12-21T13:12:14Z** [TC-007]: Pipeline emitted warning that 'amount_usd' was missing from upstream JSON payload and coalescing to NULL [TC-007]
- **2026-12-21T13:12:15Z** [TC-002]: Pipeline logged data quality check failure for null_rate_total_amount [TC-002]
- **2026-12-21T13:15:00Z** [TC-001]: Alert triggered as null rate reached 100% in warehouse.orders_daily.total_amount for 2 consecutive batch runs [TC-001]

</details>

<details><summary>Risks, Validation, and Rollback</summary>

**Impact & Blast Radius:** Revenue dashboard and finance daily report are affected by 100% missing revenue data.

**Risks**
- Incorrect scaling if currency cents are not properly divided by 100
- Downstream reports depending on old column semantics might need validation

**Validation**
- Run a dry-run test of the updated ETL query against recent raw payloads
- Verify null_rate_total_amount metric returns to 0% after pipeline execution
- Confirm downstream revenue_dashboard populates correctly

**Rollback:** Revert the ETL pipeline SQL configuration to previous version if upstream restores 'amount_usd'.

</details>

<details><summary>Missing Evidence</summary>

- None

</details>

<details><summary>Investigation Loop Trace</summary>

- initial investigation pass: REAL_INCIDENT

</details>
