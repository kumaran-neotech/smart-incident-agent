import json

from agent.graph import _fallback_package, run_investigation
from tools.readonly_tools import ReadOnlyPlatformTools


def test_external_bundle_path_is_supported(tmp_path):
    bundle = tmp_path / "incident.json"
    bundle.write_text(json.dumps({"alert": {}, "logs": [], "configs": {}, "git_commits": [], "lineage": {}, "past_incidents": []}), encoding="utf-8")
    platform = ReadOnlyPlatformTools(str(bundle))
    assert platform.data["alert"] == {}


def test_send_back_feedback_is_recorded():
    _, trace = run_investigation("false_alarm", reviewer_feedback="Check upstream lineage")
    assert any(loop.get("step") == "send_back" for loop in trace["investigation_loops"])


def test_real_incident_fallback_has_proposed_change():
    package = _fallback_package(ReadOnlyPlatformTools("schema_drift"))
    assert package["verdict"] == "REAL_INCIDENT"
    assert "proposed_diff" in package["approval_package"]["proposed_changes"]
    assert "PROPOSED" in package["approval_package"]["proposed_changes"]["proposed_diff"]
    assert package["approval_package"]["proposed_changes"]["target_file"] != "PROPOSED_CHANGE.md"
    assert package["approval_package"]["proposed_changes"]["target_repo"] != "incident-review"
