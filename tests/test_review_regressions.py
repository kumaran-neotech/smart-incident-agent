from agent.graph import _fallback_package
from tools.guardrails import mask_secrets
from tools.readonly_tools import ReadOnlyPlatformTools
from agent.evidence_validator import detect_contradictions
from agent.evidence_validator import validate_citations


def test_auth_fallback_uses_auth_domain_and_chain():
    package = _fallback_package(ReadOnlyPlatformTools("auth_permission_failure"))
    assert "auth" in package["failure_domain"].lower() or "permission" in package["failure_domain"].lower()
    assert package["causal_chain"]
    assert "data pipeline schema" not in package["failure_domain"]


def test_rate_limit_fallback_uses_api_domain_and_chain():
    package = _fallback_package(ReadOnlyPlatformTools("api_rate_limit_injection"))
    assert "external dependency" in package["failure_domain"].lower() or "api" in package["failure_domain"].lower()
    assert package["causal_chain"]
    assert "data pipeline schema" not in package["failure_domain"]


def test_failed_completion_is_not_false_alarm():
    platform = ReadOnlyPlatformTools("false_alarm")
    platform.data["logs"] = [{"message": "NOT completed: job crashed, 500 rows lost", "level": "ERROR"}]
    assert _fallback_package(platform)["verdict"] != "FALSE_ALARM"


def test_timeout_setting_is_not_real_incident():
    platform = ReadOnlyPlatformTools("false_alarm")
    platform.data["logs"] = [{"message": "request timeout setting is 30s", "level": "INFO"}]
    assert _fallback_package(platform)["verdict"] != "REAL_INCIDENT"


def test_secret_variants_are_masked():
    masked = mask_secrets(
        '"password": "s3cr3t" AWS_SECRET_ACCESS_KEY=AKIA1234567890ABCDEF '
        'postgres://admin:supersecret@db.internal:5432/app'
    )
    assert "s3cr3t" not in masked
    assert "AKIA1234567890ABCDEF" not in masked
    assert "supersecret" not in masked


def test_historical_completed_does_not_contradict_current_error():
    evidence = [
        {"tool_call_id": "TC-001", "tool": "query_logs", "data": [{"service": "worker", "level": "ERROR", "message": "job error"}]},
        {"tool_call_id": "TC-002", "tool": "search_past_incidents", "data": [{"summary": "job completed"}]},
    ]
    assert detect_contradictions(evidence) == []


def test_git_diff_service_filter_falls_back_to_other_repo_commit():
    platform = ReadOnlyPlatformTools("schema_drift")
    platform.get_git_diff(service="downstream_svc")
    assert platform.evidence[-1]["data"]


def test_additional_secret_formats_are_masked():
    masked = mask_secrets(
        "token: abc123secret AKIAIOSFODNN7EXAMPLE "
        "-----BEGIN RSA PRIVATE KEY-----\nsecret\n-----END RSA PRIVATE KEY----- "
        "+91 98765 43210"
    )
    assert "abc123secret" not in masked
    assert "AKIAIOSFODNN7EXAMPLE" not in masked
    assert "BEGIN RSA PRIVATE KEY" not in masked
    assert "98765 43210" not in masked


def test_error_backfill_logs_are_not_false_alarm():
    platform = ReadOnlyPlatformTools("false_alarm")
    platform.data["logs"] = [
        {"message": "backfill started", "level": "INFO"},
        {"message": "Partition 1 of 9 completed", "level": "INFO"},
        {"message": "Backfill aborted: disk full", "level": "ERROR"},
    ]
    assert _fallback_package(platform)["verdict"] != "FALSE_ALARM"


def test_negated_completion_is_not_self_contradictory():
    assert detect_contradictions([{"tool_call_id": "TC-001", "tool": "query_logs", "data": {"level": "ERROR", "message": "NOT completed: job crashed"}}]) == []


def test_info_row_count_is_not_api_incident():
    platform = ReadOnlyPlatformTools("api_rate_limit_injection")
    platform.data["logs"] = [{"level": "INFO", "message": "Loaded 500 rows successfully"}]
    assert _fallback_package(platform)["verdict"] != "REAL_INCIDENT"


def test_proposed_path_validation_allows_empty_and_grounded_paths():
    evidence = [{"tool_call_id": "TC-001", "tool": "get_pipeline_config", "data": {"repo": "repo-a", "file": "src/app.yaml"}}]
    base = {"root_cause": "cause [TC-001]", "causal_chain": [], "supporting_citations": ["TC-001"], "approval_package": {}}
    assert validate_citations(base, evidence)["proposed_path_invalid"] is False
    base["approval_package"] = {"proposed_changes": None}
    assert validate_citations(base, evidence)["proposed_path_invalid"] is False
    base["approval_package"] = {"proposed_changes": {"target_file": "./repo-a/src/app.yaml"}}
    assert validate_citations(base, evidence)["proposed_path_invalid"] is False

