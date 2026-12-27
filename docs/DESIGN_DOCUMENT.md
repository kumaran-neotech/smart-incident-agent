# Smart Incident Agent Design

## Architecture

`run.py` loads a scenario or external bundle and calls `agent.graph.run_investigation()`. The graph exposes ten strictly read-only tools and retains masked, stable `TC-xxx` evidence.

```mermaid
flowchart LR
  B[Bundle] --> T[Read-only tool boundary]
  T --> H[Hypotheses]
  H --> F[Falsification loop]
  F --> V[Quote/citation verification gate]
  V --> A[Human approval gate]
```

`agent.evidence_model.normalize_evidence()` converts recorded results to typed `EvidenceRecord` objects and classifies them as `DIRECT`, `SUPPORTING`, or `HISTORICAL`. `agent.evidence_validator` checks citation membership, historical-only root causes, contradictions, and deterministic confidence.

`agent.hypothesis_evaluator` evaluates candidate hypotheses against normalized evidence. It filters invalid IDs, separates support from contradiction, prevents historical-only confirmation, and emits backward-compatible report hypotheses. `agent.playbooks` provides an extensible `PlaybookRegistry` with reusable failure classes and a generic inconclusive fallback.

```python
from agent.playbooks import FailurePlaybook, default_registry

class QueueBacklog(FailurePlaybook):
    def match_signals(self, evidence_records):
        # Return CandidateHypothesis objects when queue evidence matches.
        return []

registry = default_registry()
registry.register(QueueBacklog("queue_backlog", "messaging", "HIGH", ["query_logs"]))
```

Adding a playbook does not require rewriting the orchestration layer.

## Execution and fallback

With `GEMINI_API_KEY`, Gemini is called using `gemini-2.5-flash` followed by `gemini-3.5-flash-lite`, temperature `0.0`, read-only tools, and JSON response mode. Server failures retry; client/provider failures and invalid or unsafe responses loop back to deterministic evidence re-evaluation.

Without a usable provider, the Python fallback evaluates registered playbooks and returns `REAL_INCIDENT`, `FALSE_ALARM`, or conservative `INSUFFICIENT_EVIDENCE`. It never applies remediation. Markdown, JSON, and trace outputs are written under `outputs/`.

Trace output preserves tool calls, token usage, `investigation_loops`, and `hypotheses_trace` entries showing each hypothesis status and evidence summary.

Runs use `seed=0`, `temperature=0.0`, and accept `max_tool_calls` and `timeout_seconds` safety controls.

## Security and human control

`tools.guardrails` masks common secrets, bearer headers, Stripe-style tokens, passwords, API keys, database URLs, AWS keys, PEM blocks, phone numbers, and email addresses. External logs and commits are wrapped as untrusted data. Hostile instruction-like log text is flagged and cannot select a false-alarm diagnosis. Quote verification checks excerpts against masked tool output, and a metric gate permits `FALSE_ALARM` only when recovery is structured and no active failure remains. Security events record blocked paths, mutations, prompt injections, and tool-limit events.

The system is advisory and read-only. Remediation is rendered as `PROPOSED — NOT APPLIED`; a human must approve, reject, or send back the package. No infrastructure, configuration, code, or data mutation tool exists.

## Scope and limitations

Scenarios are simulated fixtures. Contradiction detection is lexical, confidence is heuristic, and production integrations and approval persistence are not implemented. The fallback is deliberately conservative for unseen evidence.
