# AI Usage Declaration

## Gemini use

With `GEMINI_API_KEY`, `agent/graph.py::run_investigation()` creates a Google GenAI client, exposes six read-only tools, supplies `agent/prompts.py::SYSTEM_PROMPT`, and requests the defined JSON approval schema. It uses `gemini-2.5-flash`, then `gemini-3.5-flash-lite`, at `temperature=0.0`, retries selected server failures, and records usage and loop-back traces.

## Deterministic Python use

Without credentials, after client initialization failure, or after exhausted model attempts, `_fallback_package()` calls the same read-only tools and evaluates reusable playbooks through a deterministic Python fallback. It uses evidence-grounded hypotheses and returns conservative insufficient-evidence results for unseen signals.

## Evidence collection

`ReadOnlyPlatformTools` assigns each result a `TC-xxx` ID, records a trace, and stores recursively masked evidence. `tools.guardrails` masks common secrets, bearer tokens, and email addresses and wraps telemetry in `<untrusted_data>` tags.

## Recorded run totals

The committed traces record `temperature=0.0` and the following totals: `schema_drift` — 5 tool calls / 2,764 tokens; `false_alarm` — 4 tool calls / 2,520 tokens; `auth_permission_failure` — 4 tool calls / 2,596 tokens; `api_rate_limit_injection` — 11 tool calls / 2,519 tokens. Tools used were Gemini, the Codex CLI, and AI code review.

## AI-output validation

The prompt requires JSON, read-only behavior, untrusted-data treatment, and citations. The fallback derives citations from actual recorded calls. Schema, citation, contradiction, historical-only, and hypothesis evidence checks are deterministic and preserve a human approval boundary.

## AI-assisted development

This documentation and implementation work was prepared with OpenAI Codex in the repository workspace. Codex inspected the repository and updated the requested renderer, scenarios, tests, and documentation.

## Human responsibility and limitations

Humans remain responsible for verifying citations, assessing diagnosis reliability, approving/rejecting/sending back packages, and executing authorized remediation. The system does not autonomously modify infrastructure, code, configuration, or data. It does not establish production deployment, human approval, or real-world incident impact. Gemini output is not independently reconciled against every tool result, and the fallback is intentionally narrow.
