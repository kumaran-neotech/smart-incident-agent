# AI Usage Declaration

## Gemini use

With `GEMINI_API_KEY`, `agent/graph.py::run_investigation()` uses Gemini 2.5 Flash with ten strictly read-only tools at `temperature=0.0`. OpenAI Codex provided coding assistance; the deterministic Python fallback remains available when Gemini is unavailable.

## Deterministic Python use

Without credentials, after client initialization failure, or after exhausted model attempts, `_fallback_package()` calls the same read-only tools and evaluates reusable playbooks through a deterministic Python fallback. It uses evidence-grounded hypotheses and returns conservative insufficient-evidence results for unseen signals.

## Evidence collection

`ReadOnlyPlatformTools` assigns each result a `TC-xxx` ID, records a trace, and stores recursively masked evidence. `tools.guardrails` masks common secrets, bearer tokens, and email addresses and wraps telemetry in `<untrusted_data>` tags.

## Recorded run totals

The committed trace files are the source of truth for runtime model, call counts, and tokens; values must be refreshed after each live Gemini rerun. Codex provided coding assistance, Gemini 2.5 Flash is the runtime model, and deterministic Python fallback is used only when Gemini is unavailable or rejected.

## AI-output validation

The prompt requires JSON, read-only behavior, untrusted-data treatment, and citations. The fallback derives citations from actual recorded calls. Schema, citation, contradiction, historical-only, and hypothesis evidence checks are deterministic and preserve a human approval boundary.

## AI-assisted development

This documentation and implementation work was prepared with OpenAI Codex in the repository workspace. Codex inspected the repository and updated the requested renderer, scenarios, tests, and documentation.

## Human responsibility and limitations

Humans remain responsible for verifying citations, assessing diagnosis reliability, approving/rejecting/sending back packages, and executing authorized remediation. The system does not autonomously modify infrastructure, code, configuration, or data. It does not establish production deployment, human approval, or real-world incident impact. Gemini output is not independently reconciled against every tool result, and the fallback is intentionally narrow.
