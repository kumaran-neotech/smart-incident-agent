from agent.evidence_validator import validate_citations
from tools.guardrails import mask_secrets
from tools.readonly_tools import ReadOnlyPlatformTools
from agent.graph import _fallback_package, run_investigation


def test_quote_verification_and_mismatch():
    evidence = [{"tool_call_id": "TC-001", "tool": "query_logs", "data": {"message": "Carrier API returned 429"}}]
    report = {"root_cause": "cause [TC-001]", "supporting_citations": ["TC-001"], "approval_package": {}, "evidence_claims": [{"claim": "rate limit", "tool_call_id": "TC-001", "quoted_excerpt": " carrier   api returned 429 "}]}
    assert not validate_citations(report, evidence)["quote_mismatch"]
    report["evidence_claims"][0]["quoted_excerpt"] = "fabricated"
    assert validate_citations(report, evidence)["quote_mismatch"]


def test_read_repo_path_and_security_audit():
    platform = ReadOnlyPlatformTools("false_alarm")
    platform.read_repo_file("../secret")
    assert any(event["type"] == "blocked_path_traversal" for event in platform.security_events)


def test_masking_regression():
    value = 'Bearer abcdefghij123 token: secret API_KEY: abc AWS_SECRET_ACCESS_KEY=AKIA1234567890ABCDEF postgres://u:p@h/db a@b.com +91 98765 43210'
    masked = mask_secrets(value)
    assert all(secret not in masked for secret in ["abcdefghij123", "AKIA1234567890ABCDEF", "u:p", "a@b.com", "98765 43210"])


def test_stripe_style_tokens_are_masked_standalone():
    masked = mask_secrets("sk_live_fake_123456789XYZ sk_test_fake_987654321XYZ pk_live_fake_abcdefghiXYZ")
    assert "sk_live_fake_123456789XYZ" not in masked
    assert "sk_test_fake_987654321XYZ" not in masked
    assert "pk_live_fake_abcdefghiXYZ" not in masked


def test_multi_alert_bundle_has_grouped_alerts(tmp_path):
    path = tmp_path / "alerts.json"
    path.write_text('{"alerts":[{"service":"a"},{"service":"b"}],"logs":[],"configs":{},"git_commits":[],"lineage":{},"past_incidents":[]}', encoding="utf-8")
    platform = ReadOnlyPlatformTools(str(path))
    assert len(platform.data["alerts"]) == 2


def test_false_alarm_requires_recovered_metrics():
    platform = ReadOnlyPlatformTools("false_alarm")
    platform.data["metrics"] = {"job": [{"status": "degraded", "recovered": False}]}
    platform.get_metrics()
    assert _fallback_package(platform)["verdict"] != "FALSE_ALARM"


def test_run_limits_are_recorded_and_enforced():
    _, trace = run_investigation("false_alarm", max_tool_calls=1, timeout_seconds=5)
    assert trace["max_tool_calls"] == 1
    assert trace["timeout_seconds"] == 5
    assert trace["total_tool_calls"] <= 1


def test_degraded_metrics_do_not_downgrade_real_incident():
    platform = ReadOnlyPlatformTools("api_rate_limit_injection")
    platform.data["metrics"] = {"service": [{"status": "degraded", "recovered": False}]}
    platform.get_metrics()
    package = _fallback_package(platform)
    assert package["verdict"] == "REAL_INCIDENT"
