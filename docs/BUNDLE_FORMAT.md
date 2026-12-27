# Incident Bundle Format

Run any bundle with `python run.py --bundle path/to/bundle.json`. The JSON may contain `alerts` or a single `alert`, plus `logs`, `configs`, `git_commits`, `lineage`, `past_incidents`, `metrics`, `run_history`, `data_samples`, and `repo_files`. The last four feed the optional read-only tools; `repo_files` maps safe relative paths to masked snippets.

```json
{"alerts":[{"service":"orders","timestamp":"2026-01-01T00:00:00Z"}],"logs":[],"configs":{},"git_commits":[],"lineage":{},"past_incidents":[],"metrics":[],"run_history":[],"data_samples":{},"repo_files":{"src/app.py":"print('ok')"}}
```
