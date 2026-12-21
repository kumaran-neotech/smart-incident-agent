# Smart Incident Intelligence Agent (IITM FedEx SMART Center Hackathon)

A strictly **read-only**, evidence-grounded AI agentic workflow that observes abnormal data-platform signals, investigates across logs/configs/git/lineage, diagnoses root causes with confidence scores, and packages approval-ready remediation plans for human engineers.

## Architecture
- **Observe & Detect:** Classifies real incidents vs. false alarms, failure domain, and severity.
- **Investigate:** Dynamically invokes read-only tools (`get_alert_context`, `query_logs`, `get_pipeline_config`, `get_git_diff`, `get_lineage`, `search_past_incidents`).
- **Guardrails:**
  - Strict read-only tool allowlist (zero write/mutation methods).
  - Automatic secret/PII regex masking (`tools/guardrails.py`).
  - `<untrusted_data>` wrapping to block prompt injection inside logs/commits.
  - Mandatory `TC-xxx` evidence citations for every claim.
- **Human Approval Gate:** Outputs both `outputs/<scenario>_approval_package.json` and `outputs/<scenario>_approval_package.md` plus full reasoning traces (`outputs/<scenario>_trace.json`).

## One-Command Setup & Run
```bash
python -m pip install -r requirements.txt
# Add GEMINI_API_KEY=your_key to .env
python run.py --scenario schema_drift
python run.py --scenario false_alarm
