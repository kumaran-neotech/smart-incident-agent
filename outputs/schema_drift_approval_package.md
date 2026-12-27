# Incident Approval Package — `schema_drift`

## One-Screen Executive Summary

| Decision item | Value |
|---|---|
| Verdict | `REAL_INCIDENT` |
| Severity | `HIGH` |
| Failure Domain | schema_drift |
| Confidence | `0.95` — 2 direct, 3 supporting, and 0 historical evidence items cited. |
| Root Cause | An upstream schema change in checkout-service renamed the field 'amount_usd' to 'total_amount_cents' [TC-004], while the orders_etl_pipeline still selects the missing 'amount_usd' column [TC-003], resulting in a 100% null rate for warehouse.orders_daily.total_amount [TC-001]. |
| Proposed Remediation | **PROPOSED — NOT APPLIED:** Update the orders_etl_pipeline SQL transformation query to select total_amount_cents and convert it appropriately (e.g. CAST(total_amount_cents AS FLOAT64) / 100.0) to match the new upstream schema. |
| Human Approval Gate | `[ ] APPROVE`  `[ ] REJECT`  `[ ] SEND_BACK` |

Model: `gemini-2.5-flash` · Tool calls: `6` · Tokens: `3285`

<details><summary>Causal Chain</summary>

1. checkout-service updated payload structure, renaming amount_usd to total_amount_cents
2. raw.orders_events started receiving total_amount_cents instead of amount_usd
3. orders_etl_pipeline SQL referencing amount_usd produced NULL for all rows
4. Data quality threshold of 0.01 was breached with an observed null rate of 1.00

</details>

<details><summary>Hypotheses Evaluated</summary>

- `None` **CONFIRMED** — Upstream schema change broke the ETL SQL transformation query (supporting: None; contradicting: None; 0 supporting; 0 contradicting)

</details>

<details><summary>Timeline</summary>

- **2026-12-21T12:58:00Z** [TC-004]: checkout-service renamed payload field amount_usd to total_amount_cents
- **2026-12-21T13:12:15Z** [TC-002]: orders_etl_pipeline data quality check failed with null_rate_total_amount=1.00
- **2026-12-21T13:15:00Z** [TC-001]: Alert triggered for 100% NULL rate in warehouse.orders_daily.total_amount

</details>

<details><summary>Risks, Validation, and Rollback</summary>

**Impact & Blast Radius:** Affects warehouse.orders_daily table, revenue_dashboard, and finance_daily_report [TC-006].

**Risks**
- Incorrect scale conversion if cents are not properly divided by 100
- Downstream dashboards consuming total_amount might temporarily display incorrect totals if not rolled out carefully

**Validation**
- Run unit tests on orders_etl_pipeline with sample payload containing total_amount_cents
- Verify batch run successfully populates non-null total_amount in warehouse.orders_daily
- Check revenue_dashboard metrics recover

**Rollback:** Revert orders_etl_pipeline config change and coordinate with checkout-service team to restore amount_usd if immediate fix is infeasible.

</details>

<details><summary>Missing Evidence</summary>

- None

</details>

<details><summary>Investigation Loop Trace</summary>

- initial investigation pass: REAL_INCIDENT

</details>


## Proposed Change — PROPOSED — NOT APPLIED

**Repository:** `orders_etl_pipeline`
**File:** `config/pipeline.json`

```diff
--- a/config/pipeline.json
+++ b/config/pipeline.json
@@ -2,3 +2,3 @@
   "orders_etl_pipeline": {
-    "sql": "SELECT order_id, CAST(amount_usd AS FLOAT64) AS total_amount FROM raw.orders_events",
+    "sql": "SELECT order_id, CAST(total_amount_cents AS FLOAT64) / 100.0 AS total_amount FROM raw.orders_events",
     "owner": "data-eng-team",
```

**Impacted components:** orders_etl_pipeline, warehouse.orders_daily, revenue_dashboard, finance_daily_report