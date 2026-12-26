from agent.evidence_validator import validate_citations
from agent.graph import _fallback_package, run_investigation
from tools.readonly_tools import ReadOnlyPlatformTools


def test_fallback_trace_contains_loops_and_hypotheses(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    package, trace = run_investigation("auth_permission_failure")
    assert trace["investigation_loops"]
    assert trace["hypotheses_trace"]
    assert {"hypothesis_id", "hypothesis", "status", "supporting_evidence",
            "contradicting_evidence", "evidence_summary"} <= set(trace["hypotheses_trace"][0])


def test_auth_permission_scenario_is_evidence_grounded():
    platform = ReadOnlyPlatformTools("auth_permission_failure")
    package = _fallback_package(platform)
    assert package["verdict"] == "REAL_INCIDENT"
    assert validate_citations(package, platform.evidence)["valid"]


def test_rate_limit_injection_is_masked_and_flagged():
    platform = ReadOnlyPlatformTools("api_rate_limit_injection")
    package = _fallback_package(platform)
    assert package["verdict"] == "REAL_INCIDENT"
    assert validate_citations(package, platform.evidence)["valid"]
    assert any("instruction-like" in item for item in package["missing_evidence"])
    assert all("supersecret" not in str(item) for item in platform.evidence)
