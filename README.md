# Smart Incident Intelligence Agent (IITM FedEx SMART Center Hackathon)

A strictly **read-only**, evidence-grounded AI agentic workflow that observes abnormal data-platform signals, investigates across logs/configs/git/lineage, diagnoses root causes with confidence scores, and packages approval-ready remediation plans for human engineers.

If Gemini is temporarily unavailable (including HTTP 429 or 5xx responses), the
agent retries each configured model and then uses a provider-independent Python
fallback. The fallback calls the same read-only tools, cites their `TC-xxx`
evidence IDs, never assigns a fabricated numeric confidence, and returns
`INSUFFICIENT_EVIDENCE` when the retrieved facts do not establish causality.

## Architecture
- **Observe & Detect:** Classifies real incidents vs. false alarms, failure domain, and severity.
- **Investigate:** Dynamically invokes read-only tools (`get_alert_context`, `query_logs`, `get_pipeline_config`, `get_git_diff`, `get_lineage`, `search_past_incidents`).
- **Guardrails:**
  - Strict read-only tool allowlist (zero write/mutation methods).
  - Automatic secret/PII regex masking (`tools/guardrails.py`).
  - `<untrusted_data>` wrapping to block prompt injection inside logs/commits.
  - Mandatory `TC-xxx` evidence citations for every claim.
- **Human Approval Gate:** Outputs both `outputs/<scenario>_approval_package.json` and `outputs/<scenario>_approval_package.md` plus full reasoning traces (`outputs/<scenario>_trace.json`).

The fallback is generic: it uses facts present in the scenario's alert, logs,
configuration, and incident history rather than matching incident IDs or
hardcoded remediation text. Gemini output is still treated as untrusted input;
the local fallback is available so a provider outage does not prevent a safe,
read-only investigation result.

## One-Command Setup & Run
```bash
python -m pip install -r requirements.txt
# Add GEMINI_API_KEY=your_key to .env
python run.py --scenario schema_drift
python run.py --scenario false_alarm
