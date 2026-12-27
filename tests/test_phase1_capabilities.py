from agent.evidence_model import normalize_evidence
from agent.playbooks import default_registry
from tools.readonly_tools import ReadOnlyPlatformTools


def test_optional_tools_are_safe_on_legacy_bundle_and_block_traversal():
    platform = ReadOnlyPlatformTools("false_alarm")
    assert '"available": false' in platform.get_metrics()
    assert '"available": false' in platform.get_run_history()
    assert '"available": false' in platform.get_data_sample()
    assert 'path traversal blocked' in platform.read_repo_file("../secret")


def test_optional_tools_mask_bundle_content(tmp_path):
    path = tmp_path / "bundle.json"
    path.write_text('{"data_samples": {"users": [{"password": "s3cr3t"}]}, "repo_files": {"src/app.py": "token: abc123secret"}}', encoding="utf-8")
    platform = ReadOnlyPlatformTools(str(path))
    assert "s3cr3t" not in platform.get_data_sample("users")
    assert "abc123secret" not in platform.read_repo_file("src/app.py")


def test_new_structured_failure_classes_match():
    cases = {
        "gcp_quota": {"error_type": "RESOURCE_EXHAUSTED", "message": "quota limit exceeded"},
        "infrastructure_oom": {"oom_killed": True, "message": "node eviction"},
        "data_quality": {"null_rate": 1.0, "message": "null_rate spike"},
        "application_code": {"error_type": "TypeError", "message": "unhandled exception"},
        "pipeline_failure": {"job_state": "failed", "message": "DAG task failed"},
    }
    for expected, item in cases.items():
        records = normalize_evidence([{"tool_call_id": "TC-001", "tool": "query_logs", "data": item}])
        assert any(candidate.hypothesis_id == expected for candidate in default_registry().evaluate_all(records))


def test_generic_notes_include_lineage_and_next_checks():
    records = normalize_evidence([{"tool_call_id": "TC-001", "tool": "query_logs", "data": {"message": "CPU normal"}}])
    candidates = default_registry().evaluate_all(records)
    assert candidates[0].hypothesis_id == "H-GENERIC"


def test_schema_drift_does_not_confirm_data_quality():
    platform = ReadOnlyPlatformTools("schema_drift")
    platform.get_alert_context()
    platform.query_logs()
    platform.get_pipeline_config()
    platform.get_git_diff()
    platform.get_lineage()
    platform.search_past_incidents()
    records = normalize_evidence(platform.evidence)
    assert not any(candidate.hypothesis_id == "data_quality" for candidate in default_registry().evaluate_all(records))
