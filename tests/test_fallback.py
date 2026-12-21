from agent.graph import _fallback_package
from tools.readonly_tools import ReadOnlyPlatformTools


def test_schema_drift_is_evidence_based():
    platform = ReadOnlyPlatformTools("schema_drift")
    package = _fallback_package(platform)
    assert package["verdict"] == "REAL_INCIDENT"
    assert "amount_usd" in package["root_cause"]
    assert "TC-" in package["root_cause"]


def test_false_alarm_requires_recovery_evidence():
    platform = ReadOnlyPlatformTools("false_alarm")
    package = _fallback_package(platform)
    assert package["verdict"] == "FALSE_ALARM"
    assert "scheduled" in package["root_cause"].lower()
    assert package["supporting_citations"]


def test_unknown_evidence_is_inconclusive():
    platform = ReadOnlyPlatformTools("false_alarm")
    platform.data["logs"] = [{"message": "CPU remains high"}]
    package = _fallback_package(platform)
    assert package["verdict"] == "INSUFFICIENT_EVIDENCE"


def test_citations_are_real_tool_calls():
    platform = ReadOnlyPlatformTools("schema_drift")
    package = _fallback_package(platform)
    actual = {item["tool_call_id"] for item in platform.trace}
    citations = set(package["supporting_citations"])
    assert citations <= actual
