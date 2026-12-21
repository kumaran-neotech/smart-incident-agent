# Incident Approval Package — `schema_drift`

- **Verdict:** `REAL_INCIDENT`
- **Severity:** `HIGH`
- **Failure Domain:** Data Pipeline / Schema Drift
- **Confidence:** 1.0 — Explicit log warnings directly identify the missing column name ('amount_usd') and available keys ('total_amount_cents', 'currency'), matching the pipeline configuration SQL.
- **Model / Tool Calls / Tokens:** `gemini-2.5-flash` | `6` calls | `2956` tokens

## Root Cause
Schema drift between upstream order event producer (which now outputs 'total_amount_cents') and the orders_etl_pipeline transformation logic (which expects 'amount_usd'), resulting in 100% null values for total_amount in the data warehouse.

## Causal Chain
1. Upstream service updated its schema/payload to emit 'total_amount_cents' instead of 'amount_usd'.
2. The orders_etl_pipeline SQL logic attempted to read 'amount_usd', which was absent.
3. Pipeline coalesced missing column to NULL, producing 100% null rate for total_amount in warehouse.orders_daily.
4. Data quality monitoring triggered alert SIG-2026-0142.

## Timeline
- **2026-12-21T13:12:14Z** [TC-002]: Orders ETL pipeline logged warning that column 'amount_usd' was not found in incoming JSON payload, coalescing to NULL while available keys were ['order_id', 'total_amount_cents', 'currency']
- **2026-12-21T13:12:15Z** [TC-002]: Data quality check failed with 100% null rate on total_amount
- **2026-12-21T13:15:00Z** [TC-001]: Alert SIG-2026-0142 fired due to 100% NULL rate in warehouse.orders_daily.total_amount over the last 2 batch runs

## Supporting Citations
`TC-001`, `TC-002`, `TC-003`, `TC-006`

## Missing Evidence

---
## Recommended Remediation (Human Approval Required)
Update the orders_etl_pipeline SQL transformation config to correctly parse 'total_amount_cents' (converting from cents to dollars if necessary, e.g., CAST(total_amount_cents AS FLOAT64) / 100.0) or coordinate with the upstream producer team to restore the 'amount_usd' field.

**Impact & Blast Radius:** Affects warehouse.orders_daily, downstream revenue dashboards, and finance daily reports.

### Risks
- Incorrect currency unit scaling if cents are not properly converted to dollars.
- Downstream reports relying on total_amount will continue showing nulls or incorrect values until fixed.

### Validation Steps
- Run a dry-run test of the updated orders_etl_pipeline query against recent raw events.
- Verify that null_rate_total_amount drops below the 1% threshold.
- Check downstream revenue_dashboard and finance_daily_report for data freshness and correctness.

### Rollback Plan
Revert the pipeline configuration change and pause batch ingestion if transformation logic causes parsing errors.

> **Decision Gate:** `APPROVE`
