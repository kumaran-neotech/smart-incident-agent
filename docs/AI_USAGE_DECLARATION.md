# AI Usage Declaration

## Gemini use

With `GEMINI_API_KEY`, `agent/graph.py::run_investigation()` creates a Google GenAI client, exposes six read-only tools, supplies `agent/prompts.py::SYSTEM_PROMPT`, and requests the defined JSON approval schema. It retries selected server failures and tries the configured model followed by a model fallback. The checked-in false-alarm trace records `gemini-2.5-flash`.

## Deterministic Python use

Without credentials, after client initialization failure, or after exhausted model attempts, `_fallback_package()` calls the same read-only tools and applies deterministic text relationships for schema drift, scheduled work, and insufficient evidence. It sets confidence to `None` rather than inventing a score.

## Evidence collection

`ReadOnlyPlatformTools` assigns each result a `TC-xxx` ID, records a trace, and stores recursively masked evidence. `tools.guardrails` masks common secrets, bearer tokens, and email addresses and wraps telemetry in `<untrusted_data>` tags.

## AI-output validation

The prompt requires JSON, read-only behavior, untrusted-data treatment, and citations. The fallback derives citations from actual recorded calls. A comprehensive post-generation validator for Gemini output, fabricated or missing citations, evidence classes, and contradictions is not implemented; these are planned controls, not current claims.

## AI-assisted development

This documentation was prepared with OpenAI Codex in the repository workspace. Codex inspected the repository and existing artifacts and wrote documentation only. No core logic, scenario data, or generated output artifact was modified for this documentation task. No additional prior development tool or model is claimed because the repository contains no session log for one.

## Human responsibility and limitations

Humans remain responsible for verifying citations, assessing diagnosis reliability, approving/rejecting/sending back packages, and executing authorized remediation. The system does not autonomously modify infrastructure, code, configuration, or data. It does not establish production deployment, human approval, or real-world incident impact. Gemini output is not independently reconciled against every tool result, and the fallback is intentionally narrow.
