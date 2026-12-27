import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List
from tools.guardrails import mask_secrets, wrap_untrusted_data, audit_security_event, security_events_for_text

SCENARIOS_DIR = Path("scenarios")


class ReadOnlyPlatformTools:
    """Strictly read-only tool interface over a simulated live data platform."""

    def __init__(self, scenario_name: str, max_tool_calls: int | None = None, timeout_seconds: float | None = None):
        candidate = Path(scenario_name)
        self.scenario_path = candidate if candidate.suffix == ".json" and candidate.exists() else SCENARIOS_DIR / f"{scenario_name}.json"
        if not self.scenario_path.exists():
            raise FileNotFoundError(f"Scenario not found: {self.scenario_path}")
        self.data: Dict[str, Any] = json.loads(self.scenario_path.read_text(encoding="utf-8"))
        self.trace: List[Dict[str, Any]] = []
        self.evidence: List[Dict[str, Any]] = []
        self.call_count = 0
        self.max_tool_calls = max_tool_calls
        self.timeout_seconds = timeout_seconds
        self.started_at = datetime.now(timezone.utc)
        self.security_events: List[Dict[str, Any]] = []

    def _record(self, tool_name: str, args: Dict[str, Any], raw_result: Any) -> str:
        if self.timeout_seconds is not None and (datetime.now(timezone.utc) - self.started_at).total_seconds() >= self.timeout_seconds:
            audit_security_event(self.security_events, "timeout", tool_name)
            return "[blocked: timeout exceeded]"
        self.security_events.extend(security_events_for_text(json.dumps(raw_result)))
        self.security_events.extend(security_events_for_text(json.dumps(args)))
        if self.max_tool_calls is not None and self.call_count >= self.max_tool_calls:
            audit_security_event(self.security_events, "tool_call_limit", tool_name)
            return "[blocked: max_tool_calls exceeded]"
        self.call_count += 1
        call_id = f"TC-{self.call_count:03d}"
        safe_payload = wrap_untrusted_data(
            source=f"{tool_name} ({call_id})",
            content=json.dumps(raw_result, indent=2),
        )
        self.trace.append({
            "tool_call_id": call_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "tool": tool_name,
            "arguments": args,
            "result_preview": safe_payload[:600],
        })
        def mask_value(value: Any) -> Any:
            if isinstance(value, str):
                return mask_secrets(value)
            if isinstance(value, list):
                return [mask_value(item) for item in value]
            if isinstance(value, dict):
                return {key: mask_value(item) for key, item in value.items()}
            return value

        self.evidence.append({
            "tool_call_id": call_id,
            "tool": tool_name,
            "arguments": args,
            "data": mask_value(raw_result),
        })
        return f"[{call_id}]\n{safe_payload}"

    def get_alert_context(self) -> str:
        """Retrieve the triggering abnormal signal, metric threshold, and alert metadata."""
        return self._record("get_alert_context", {}, self.data.get("alert", {"alerts": self.data.get("alerts", [])}))

    def query_logs(self, service: str = "", level: str = "") -> str:
        """Read-only log query filtered optionally by service name and log level (INFO/WARN/ERROR)."""
        logs = self.data.get("logs", [])
        filtered = [
            l for l in logs
            if (not service or service.lower() in l.get("service", "").lower())
            and (not level or level.upper() == l.get("level", "").upper())
        ]
        return self._record("query_logs", {"service": service, "level": level}, filtered)

    def get_pipeline_config(self, service: str = "") -> str:
        """Read-only lookup of pipeline config, SQL/transformation logic, or schema contracts."""
        configs = self.data.get("configs", {})
        if service and service in configs:
            result = {service: configs[service]}
        else:
            result = configs
        return self._record("get_pipeline_config", {"service": service}, result)

    def get_git_diff(self, repo: str = "", service: str = "") -> str:
        """Read-only inspection of recent commits/diffs across services."""
        commits = self.data.get("git_commits", [])
        requested = repo or service
        if requested:
            filtered = [c for c in commits if requested.lower() in c.get("repo", "").lower() or requested.lower() in c.get("service", "").lower()]
            commits = filtered or commits
        return self._record("get_git_diff", {"repo": repo, "service": service}, commits)

    def get_lineage(self, asset: str = "") -> str:
        """Read-only dependency/lineage lookup showing upstream and downstream services."""
        lineage = self.data.get("lineage", {})
        if asset and asset in lineage:
            result = {asset: lineage[asset]}
        else:
            result = lineage
        return self._record("get_lineage", {"asset": asset}, result)

    def search_past_incidents(self, keyword: str = "") -> str:
        """Read-only search across historical postmortems and known incident patterns."""
        incidents = self.data.get("past_incidents", [])
        if keyword:
            kw = keyword.lower()
            incidents = [i for i in incidents if kw in json.dumps(i).lower()]
        return self._record("search_past_incidents", {"keyword": keyword}, incidents)

    def get_metrics(self, service: str | None = None) -> str:
        metrics = self.data.get("metrics")
        if metrics is None:
            return self._record("get_metrics", {"service": service}, {"available": False, "items": []})
        result = metrics.get(service, metrics) if service and isinstance(metrics, dict) else metrics
        return self._record("get_metrics", {"service": service}, {"available": True, "items": result if isinstance(result, list) else [result]})

    def get_run_history(self, job: str | None = None) -> str:
        runs = self.data.get("run_history")
        if runs is None:
            return self._record("get_run_history", {"job": job}, {"available": False, "items": []})
        items = [r for r in runs if not job or str(r.get("job", "")).lower() == job.lower()] if isinstance(runs, list) else []
        return self._record("get_run_history", {"job": job}, {"available": True, "items": items})

    def get_data_sample(self, dataset: str | None = None) -> str:
        samples = self.data.get("data_samples")
        if samples is None:
            return self._record("get_data_sample", {"dataset": dataset}, {"available": False, "items": []})
        result = samples.get(dataset, samples) if dataset and isinstance(samples, dict) else samples
        return self._record("get_data_sample", {"dataset": dataset}, {"available": True, "items": result if isinstance(result, list) else [result]})

    def read_repo_file(self, path: str) -> str:
        if not path or ".." in Path(path).parts or Path(path).is_absolute():
            audit_security_event(self.security_events, "blocked_path_traversal", path)
            return self._record("read_repo_file", {"path": path}, {"available": False, "items": [], "error": "path traversal blocked"})
        files = self.data.get("repo_files", {})
        if path not in files:
            return self._record("read_repo_file", {"path": path}, {"available": False, "items": []})
        return self._record("read_repo_file", {"path": path}, {"available": True, "path": path, "content": mask_secrets(str(files[path]))})
