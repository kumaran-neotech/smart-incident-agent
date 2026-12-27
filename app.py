"""Lightweight Streamlit demo for the read-only incident approval gate."""
import json
from pathlib import Path

import streamlit as st

from agent.graph import run_investigation, append_decision_audit

ROOT = Path(__file__).parent
SCENARIOS = ROOT / "scenarios"
OUTPUTS = ROOT / "outputs"


def _load_artifacts(scenario: str):
    package_path = OUTPUTS / f"{scenario}_approval_package.json"
    trace_path = OUTPUTS / f"{scenario}_trace.json"
    if not package_path.exists() or not trace_path.exists():
        return None
    return json.loads(package_path.read_text(encoding="utf-8")), json.loads(trace_path.read_text(encoding="utf-8"))


def _show_hypotheses(trace: dict, package: dict):
    hypotheses = trace.get("hypotheses_trace", [])
    if not hypotheses:
        for item in package.get("hypotheses_tested", []):
            hypotheses.append(item)
    if not hypotheses:
        st.info("No hypotheses were recorded.")
    for index, hypothesis in enumerate(hypotheses, 1):
        with st.expander(f"{index}. {hypothesis.get('hypothesis_id', 'unidentified')} — {hypothesis.get('status', 'UNKNOWN')}"):
            st.write(hypothesis.get("hypothesis", ""))
            st.write("Supporting evidence:", ", ".join(hypothesis.get("supporting_evidence", [])) or "None")
            st.write("Contradicting evidence:", ", ".join(hypothesis.get("contradicting_evidence", [])) or "None")
            if hypothesis.get("evidence_summary"):
                st.caption(hypothesis["evidence_summary"])

def _show_evidence(trace: dict, package: dict):
    import re
    cited = set()
    for value in [package.get("root_cause", ""), *package.get("causal_chain", []), *package.get("supporting_citations", [])]:
        cited.update(re.findall(r"TC-\d{3}", str(value)))
    for record in trace.get("evidence", trace.get("tool_trace", [])):
        if record.get("tool_call_id") in cited:
            with st.expander(record["tool_call_id"]):
                st.json(record)


def _approval_gate(scenario: str, remediation: str):
    st.subheader("Human Approval Gate")
    st.warning(f"PROPOSED — NOT APPLIED\n\n{remediation}")
    decision = st.radio("Record a human decision", ["APPROVE", "REJECT", "SEND_BACK"],
                        key=f"decision_choice_{scenario}", horizontal=True)
    feedback = st.text_input("Reviewer feedback", key=f"reviewer_feedback_{scenario}") if decision == "SEND_BACK" else ""
    if st.button("Confirm decision", key=f"confirm_decision_{scenario}"):
        st.session_state.setdefault("approval_decisions", {})[scenario] = decision
        append_decision_audit(scenario, decision, feedback=feedback)
        if decision == "SEND_BACK" and feedback:
            st.session_state[f"send_back_feedback_{scenario}"] = feedback
        st.success(f"Decision recorded: {decision}. No changes were applied.")
    recorded = st.session_state.get("approval_decisions", {}).get(scenario)
    if recorded:
        st.info(f"Current recorded decision: {recorded} — advisory only; no remediation was applied.")


def main():
    st.set_page_config(page_title="Smart Incident Agent", layout="wide")
    st.title("Smart Incident Agent")
    st.caption("Evidence-grounded, read-only incident review")

    scenarios = sorted(path.stem for path in SCENARIOS.glob("*.json"))
    if not scenarios:
        st.error("No JSON scenarios found in scenarios/.")
        return
    scenario = st.sidebar.selectbox("Scenario", scenarios)
    use_existing = st.sidebar.checkbox("Load existing output artifacts", value=True)
    run_live = st.sidebar.button("Run investigation live", type="primary")

    artifacts = _load_artifacts(scenario) if use_existing and not run_live else None
    if run_live:
        st.session_state.setdefault("approval_decisions", {}).pop(scenario, None)
        with st.spinner("Running read-only investigation..."):
            artifacts = run_investigation(scenario)
            st.session_state.setdefault("live_investigations", {})[scenario] = artifacts
    elif scenario in st.session_state.get("live_investigations", {}):
        artifacts = st.session_state.get("live_investigations", {}).get(scenario)
    if artifacts is None:
        st.info("Choose existing artifacts or click 'Run investigation live'.")
        return

    package, trace = artifacts
    approval = package.get("approval_package", {})
    st.header("One-Screen Executive Summary")
    summary = {
        "Verdict": package.get("verdict", "UNKNOWN"),
        "Severity": package.get("severity", "UNKNOWN"),
        "Failure Domain": package.get("failure_domain", "N/A"),
        "Confidence": package.get("confidence", "N/A"),
        "Root Cause": package.get("root_cause", "N/A"),
        "First Affected Component": package.get("first_affected_component", "N/A"),
        "Severity Justification": package.get("severity_justification", "N/A"),
    }
    st.table(summary)
    _approval_gate(scenario, approval.get("recommended_remediation", "No remediation recommendation."))
    send_back_feedback = st.session_state.pop(f"send_back_feedback_{scenario}", None)
    if send_back_feedback:
        st.session_state.setdefault("approval_decisions", {}).pop(scenario, None)
        with st.spinner("Running reviewer feedback pass..."):
            artifacts = run_investigation(scenario, reviewer_feedback=send_back_feedback)
            st.session_state.setdefault("live_investigations", {})[scenario] = artifacts
        st.rerun()
    if approval.get("proposed_changes"):
        changes = approval["proposed_changes"]
        st.subheader("Proposed Change — PROPOSED — NOT APPLIED")
        st.code(f"Repository: {changes.get('target_repo')}\nFile: {changes.get('target_file')}\n\n{changes.get('proposed_diff', '')}", language="diff")

    tabs = st.tabs(["Causal Chain", "Hypotheses", "Timeline", "Risks / Validation / Rollback", "Missing Evidence", "Reasoning Trace"])
    with tabs[0]:
        for index, step in enumerate(package.get("causal_chain", []), 1):
            st.write(f"{index}. {step}")
    with tabs[1]:
        _show_hypotheses(trace, package)
    with tabs[2]:
        for item in package.get("timeline", []):
            st.write(f"**{item.get('timestamp', '')}** [{item.get('citation', '')}] {item.get('event', '')}")
    with tabs[3]:
        st.write("**Impact and blast radius:**", approval.get("impact_and_blast_radius", "N/A"))
        st.write("**Risks:**", approval.get("risks", []))
        st.write("**Validation:**", approval.get("validation_steps", []))
        st.write("**Rollback:**", approval.get("rollback_plan", "N/A"))
    with tabs[4]:
        for item in package.get("missing_evidence", []) or ["None"]:
            st.write(f"- {item}")
    with tabs[5]:
        st.write("Investigation loops")
        st.json(trace.get("investigation_loops", []))
        st.write("Tool trace")
        st.json(trace.get("tool_trace", []))
    st.subheader("Cited Evidence")
    _show_evidence(trace, package)
    st.subheader("Security & Guardrails")
    st.json(trace.get("security_events", []))


if __name__ == "__main__":
    main()
