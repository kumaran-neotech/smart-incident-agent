# Smart Incident Agent Design

## Architecture

`run.py` loads a scenario and calls `agent.graph.run_investigation()`. The graph exposes only six read-only tools: alert context, logs, pipeline configuration, Git diff, lineage, and historical incidents. Tool results receive stable `TC-xxx` IDs, are recursively masked, and are retained in an auditable trace.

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

## Security and human control

`tools.guardrails` masks common secrets, bearer tokens, passwords, API keys, and email addresses. External logs and commits are wrapped as untrusted data. Hostile instruction-like log text is flagged and cannot select a false-alarm diagnosis. Citation validation ensures claims refer to recorded evidence; historical evidence cannot independently confirm a root cause.

The system is advisory and read-only. Remediation is rendered as `PROPOSED — NOT APPLIED`; a human must approve, reject, or send back the package. No infrastructure, configuration, code, or data mutation tool exists.

## Scope and limitations

Scenarios are simulated fixtures. Contradiction detection is lexical, confidence is heuristic, and production integrations and approval persistence are not implemented. The fallback is deliberately conservative for unseen evidence.
