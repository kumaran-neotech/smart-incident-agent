import argparse
import json
from pathlib import Path
from dotenv import load_dotenv

from agent.graph import run_investigation

OUTPUTS_DIR = Path("outputs")


def render_markdown_report(scenario: str, pkg: dict, trace: dict) -> str:
    ap = pkg.get("approval_package", {})
    hypotheses = trace.get("hypotheses_trace", [])
    loops = trace.get("investigation_loops", [])
    lines = [
        f"# Incident Approval Package — `{scenario}`", "",
        "## One-Screen Executive Summary", "",
        "| Decision item | Value |", "|---|---|",
        f"| Verdict | `{pkg.get('verdict', 'UNKNOWN')}` |",
        f"| Severity | `{pkg.get('severity', 'UNKNOWN')}` |",
        f"| Failure Domain | {pkg.get('failure_domain', 'N/A')} |",
        f"| Confidence | `{pkg.get('confidence', 'N/A')}` — {pkg.get('confidence_rationale', '')} |",
        f"| Root Cause | {pkg.get('root_cause', 'N/A')} |",
        f"| First Affected Component | {pkg.get('first_affected_component', 'N/A')} |",
        f"| Severity Justification | {pkg.get('severity_justification', 'N/A')} |",
        f"| Proposed Remediation | **PROPOSED — NOT APPLIED:** {ap.get('recommended_remediation', 'N/A')} |",
        "| Human Approval Gate | `[ ] APPROVE`  `[ ] REJECT`  `[ ] SEND_BACK` |", "",
        f"Model: `{trace['model']}` · Tool calls: `{trace['total_tool_calls']}` · Tokens: `{trace['token_usage'].get('total_tokens')}`", "",
        "<details><summary>Causal Chain</summary>", "",
        *[f"{i + 1}. {step}" for i, step in enumerate(pkg.get("causal_chain", []))], "", "</details>", "",
        "<details><summary>Hypotheses Evaluated</summary>", "",
        *[f"- `{h.get('hypothesis_id')}` **{h.get('status')}** — {h.get('hypothesis')} (supporting: {', '.join(h.get('supporting_evidence', [])) or 'None'}; contradicting: {', '.join(h.get('contradicting_evidence', [])) or 'None'}; {h.get('evidence_summary', '')})" for h in hypotheses], "", "</details>", "",
        "<details><summary>Timeline</summary>", "",
        *[f"- **{t.get('timestamp', '')}** [{t.get('citation', '')}]: {t.get('event', '')}" for t in pkg.get("timeline", [])], "", "</details>", "",
        "<details><summary>Risks, Validation, and Rollback</summary>", "",
        f"**Impact & Blast Radius:** {ap.get('impact_and_blast_radius', 'N/A')}", "", "**Risks**",
        *[f"- {r}" for r in ap.get("risks", [])], "", "**Validation**",
        *[f"- {v}" for v in ap.get("validation_steps", [])], "", f"**Rollback:** {ap.get('rollback_plan', 'N/A')}", "", "</details>", "",
        "<details><summary>Missing Evidence</summary>", "",
        *([f"- {m}" for m in pkg.get("missing_evidence", [])] or ["- None"]), "", "</details>", "",
        "<details><summary>Investigation Loop Trace</summary>", "",
        *[f"- {loop.get('step', 'loop')}: {loop.get('outcome', '')}" for loop in loops], "", "</details>", "",
    ]
    changes = ap.get("proposed_changes")
    if changes:
        lines += ["", "## Proposed Change — PROPOSED — NOT APPLIED", "", f"**Repository:** `{changes.get('target_repo', 'N/A')}`", f"**File:** `{changes.get('target_file', 'N/A')}`", "", "```diff", changes.get("proposed_diff", ""), "```", "", f"**Impacted components:** {', '.join(changes.get('impacted_components', []))}"]
    return "\n".join(lines)


def main():
    load_dotenv()
    parser = argparse.ArgumentParser(description="Run the read-only Incident Intelligence Agent.")
    parser.add_argument("--scenario", default="schema_drift", help="Scenario filename without .json")
    parser.add_argument("--bundle", help="Path to an external incident JSON bundle")
    args = parser.parse_args()
    OUTPUTS_DIR.mkdir(exist_ok=True)
    investigation_target = args.bundle or args.scenario
    output_name = Path(args.bundle).stem if args.bundle else args.scenario
    print(f"[*] Starting read-only investigation for scenario: {investigation_target}")
    package, trace = run_investigation(investigation_target)
    pkg_json_path = OUTPUTS_DIR / f"{output_name}_approval_package.json"
    pkg_md_path = OUTPUTS_DIR / f"{output_name}_approval_package.md"
    trace_path = OUTPUTS_DIR / f"{output_name}_trace.json"
    pkg_json_path.write_text(json.dumps(package, indent=2), encoding="utf-8")
    pkg_md_path.write_text(render_markdown_report(output_name, package, trace), encoding="utf-8")
    trace_path.write_text(json.dumps(trace, indent=2), encoding="utf-8")
    print(f"[+] Verdict: {package.get('verdict')} | Severity: {package.get('severity')} | Confidence: {package.get('confidence')}")
    print(f"[+] Tool calls: {trace['total_tool_calls']} | Total tokens: {trace['token_usage'].get('total_tokens')}")
    print(f"[+] Saved:\n    - {pkg_json_path}\n    - {pkg_md_path}\n    - {trace_path}")


if __name__ == "__main__":
    main()
