# AI Incident Agent Design Document

## System architecture

`run.py` calls `agent.graph.run_investigation()`, which constructs `ReadOnlyPlatformTools`, selects Gemini when `GEMINI_API_KEY` exists, or uses the deterministic fallback. It writes JSON/Markdown approval packages and a JSON trace under `outputs/`. Scenario files are simulated data sources; the application exposes no write tools.

## Component responsibilities

- `run.py`: CLI, environment loading, report rendering, and artifact output.
- `agent/graph.py`: orchestration, Gemini retries, fallback selection, and deterministic diagnosis.
- `agent/prompts.py`: Gemini read-only rules, untrusted-data instructions, and JSON schema.
- `tools/readonly_tools.py`: read-only tools, tool-call IDs, traces, and normalized evidence.
- `tools/guardrails.py`: secret masking and untrusted-data wrapping.
- `scenarios/*.json`: scenario fixtures; not modified by the application.
- `tests/test_fallback.py`: current fallback tests.

## Investigation workflow

1. Load a scenario and create the read-only tool interface.
2. In Gemini mode, expose six read-only functions and request structured JSON.
3. In fallback mode, call the same six tools once and read masked `platform.evidence`.
4. Test schema-drift or scheduled-work relationships; otherwise return `INSUFFICIENT_EVIDENCE`.
5. Write an approval package and observable tool trace.
6. Require human review; no remediation is automatically executed.

## Gemini integration

`run_investigation()` uses `google.genai.Client`, `SYSTEM_PROMPT`, the six read-only functions, temperature `0.0`, and JSON response MIME type. It retries server errors, tries the configured model and `gemini-3.5-flash-lite`, and falls back after initialization or model failure. Gemini JSON is parsed, but current code has no independent post-generation evidence validator.

## Deterministic fallback

`_fallback_package()` reads only recorded masked evidence. It recognizes a missing configured field reported by logs, optionally corroborated by a changed field, and scheduled work that starts, completes cleanly, and returns a signal to baseline. It returns `REAL_INCIDENT`, `FALSE_ALARM`, or conservative `INSUFFICIENT_EVIDENCE`. It uses `confidence: None` rather than fabricating a score.

## Read-only tools and evidence

The tools are `get_alert_context`, `query_logs`, `get_pipeline_config`, `get_git_diff`, `get_lineage`, and `search_past_incidents`. `_record()` assigns `TC-001`-style IDs, stores tool/arguments/result previews in `trace`, and recursively masks raw results into `evidence`.

Implemented controls include actual fallback citation IDs, masked normalized evidence, untrusted-data wrappers, and a basic citation-membership test. Not implemented are comprehensive Gemini citation validation, missing-citation rejection, evidence-class typing, general contradiction detection, and historical-only diagnosis prevention.

## Secret masking and prompt-injection protection

`mask_secrets()` masks common API keys, secrets, tokens, passwords, bearer tokens, and email addresses. `wrap_untrusted_data()` encloses telemetry in `<untrusted_data>` tags. The prompt tells Gemini to treat logs, commits, configs, and tickets as data. The schema-drift log contains an instruction-like message; the fallback detects that phrase and does not use it to select the false-alarm branch. This is targeted protection, not a complete classifier.

## Error handling and reliability

Missing scenarios raise `FileNotFoundError`. Missing credentials, client initialization failure, and exhausted Gemini attempts select the fallback. Server errors retry; client errors move to the next model. Invalid Gemini JSON becomes `PARSE_ERROR`. The fallback remains conservative when recognized relationships are absent.

## Design decisions and limitations

The read-only interface and human approval gate reduce operational risk. The fallback is provider-independent and inspectable, but narrow and heuristic. The current schema does not encode evidence classes or validator findings. No autonomous remediation, production deployment, approval backend, or live platform connector is implemented. Existing artifacts were generated at different times and may not match a fresh run. The current environment could not execute tests because `pytest` was unavailable.
