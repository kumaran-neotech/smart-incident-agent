from agent.evidence_model import normalize_evidence
from agent.playbooks import FailurePlaybook, PlaybookRegistry, default_registry


def records(text, tool="query_logs"):
    return normalize_evidence([{"tool_call_id": "TC-001", "tool": tool, "data": {"message": text}}])


def test_registry_registration_and_custom_extension():
    registry = PlaybookRegistry()
    custom = FailurePlaybook("custom", "custom", "LOW", matcher=lambda evidence: [])
    registry.register(custom)
    assert registry.list_classes() == ["custom"]


def test_all_required_playbooks_are_registered():
    assert default_registry().list_classes() == [
        "schema_or_contract_change", "scheduled_or_false_alarm", "auth_permissions_connectivity",
        "api_rate_limit_or_dependency", "sql_or_transformation_error", "gcp_quota",
        "infrastructure_oom", "data_quality", "application_code", "pipeline_failure"]


def test_failure_class_matching():
    registry = default_registry()
    cases = [
        ("Column 'amount' not found; config SELECT amount", "expects field"),
        ("starting scheduled job; completed with zero errors; maintenance window", "scheduled work"),
        ("request failed with 403 permission denied", "Authentication"),
        ("upstream returned 429 rate limit", "rate limiting"),
        ("SQL syntax error in transformation", "SQL or transformation"),
    ]
    for message, expected_text in cases:
        candidates = registry.evaluate_all(records(message))
        assert expected_text.lower() in candidates[0].hypothesis.lower()


def test_generic_fallback_is_inconclusive():
    candidates = default_registry().evaluate_all(records("CPU remains elevated"))
    assert candidates[0].hypothesis_id == "H-GENERIC"


def test_remediation_is_explicitly_proposed_and_not_applied():
    playbook = FailurePlaybook("custom", "custom", "LOW")
    result = playbook.build_remediation("CONFIRMED", "cause", ["TC-001"])
    assert result["execution_status"] == "PROPOSED / NOT APPLIED"
