from agent.graph import _fallback_package
from tools.guardrails import mask_secrets
from tools.readonly_tools import ReadOnlyPlatformTools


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

