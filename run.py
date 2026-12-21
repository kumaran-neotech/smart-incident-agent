import argparse
import json
from pathlib import Path
from dotenv import load_dotenv

from agent.graph import run_investigation

OUTPUTS_DIR = Path("outputs")


def render_markdown_report(scenario: str, pkg: dict, trace: dict) -> str:
    ap = pkg.get("approval_package", {})
    lines = [
        f"# Incident Approval Package — `{scenario}`",
        "",
        f"- **Verdict:** `{pkg.get('verdict', 'UNKNOWN')}`",
        f"- **Severity:** `{pkg.get('severity', 'UNKNOWN')}`",
        f"- **Failure Domain:** {pkg.get('failure_domain', 'N/A')}",
        f"- **Confidence:** {pkg.get('confidence', 'N/A')} — {pkg.get('confidence_rationale', '')}",
        f"- **Model / Tool Calls / Tokens:** `{trace['model']}` | `{trace['total_tool_calls']}` calls | `{trace['token_usage'].get('total_tokens')}` tokens",
        "",
        "## Root Cause",
        pkg.get("root_cause", "N/A"),
        "",
        "## Causal Chain",
        *[f"{i+1}. {step}" for i, step in enumerate(pkg.get("causal_chain", []))],
        "",
        "## Timeline",
        *[
            f"- **{t.get('timestamp', '')}** [{t.get('citation', '')}]: {t.get('event', '')}"
            for t in pkg.get("timeline", [])
        ],
        "",
        "## Supporting Citations",
        ", ".join(f"`{c}`" for c in pkg.get("supporting_citations", [])) or "None",
        "",
        "## Missing Evidence",
        *[f"- {m}" for m in pkg.get("missing_evidence", [])],
        "",
        "---",
        "## Recommended Remediation (Human Approval Required)",
        ap.get("recommended_remediation", "N/A"),
        "",
        f"**Impact & Blast Radius:** {ap.get('impact_and_blast_radius', 'N/A')}",
        "",
        "### Risks",
        *[f"- {r}" for r in ap.get("risks", [])],
        "",
        "### Validation Steps",
        *[f"- {v}" for v in ap.get("validation_steps", [])],
        "",
        "### Rollback Plan",
        ap.get("rollback_plan", "N/A"),
        "",
        f"> **Decision Gate:** `{ap.get('human_action_required', 'APPROVE | REJECT | SEND_BACK')}`",
        "",
    ]
    return "\n".join(lines)


def main():
    load_dotenv()
    parser = argparse.ArgumentParser(description="Run the read-only Incident Intelligence Agent.")
    parser.add_argument("--scenario", default="schema_drift", help="Scenario filename without .json")
    args = parser.parse_args()

    OUTPUTS_DIR.mkdir(exist_ok=True)
    print(f"[*] Starting read-only investigation for scenario: {args.scenario}")

    package, trace = run_investigation(args.scenario)

    pkg_json_path = OUTPUTS_DIR / f"{args.scenario}_approval_package.json"
    pkg_md_path = OUTPUTS_DIR / f"{args.scenario}_approval_package.md"
    trace_path = OUTPUTS_DIR / f"{args.scenario}_trace.json"

    pkg_json_path.write_text(json.dumps(package, indent=2), encoding="utf-8")
    pkg_md_path.write_text(render_markdown_report(args.scenario, package, trace), encoding="utf-8")
    trace_path.write_text(json.dumps(trace, indent=2), encoding="utf-8")

    print(f"[+] Verdict: {package.get('verdict')} | Severity: {package.get('severity')} | Confidence: {package.get('confidence')}")
    print(f"[+] Tool calls: {trace['total_tool_calls']} | Total tokens: {trace['token_usage'].get('total_tokens')}")
    print(f"[+] Saved:\n    - {pkg_json_path}\n    - {pkg_md_path}\n    - {trace_path}")


if __name__ == "__main__":
    main()
