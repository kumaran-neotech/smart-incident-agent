import json

import pytest
from pydantic import ValidationError

from agent.report_schema import validate_report


def base_report():
    return {
        "is_real_incident": True,
        "verdict": "REAL_INCIDENT",
        "failure_domain": "data pipeline",
        "severity": "HIGH",
        "timeline": [{"timestamp": "t", "event": "observed [TC-001]", "citation": "TC-001"}],
        "hypotheses_tested": [{"hypothesis": "field mismatch", "status": "CONFIRMED", "evidence": "[TC-001]"}],
        "root_cause": "field mismatch [TC-001]",
        "causal_chain": ["input changed [TC-001]"],
        "confidence": 0.8,
        "confidence_rationale": "direct evidence",
        "missing_evidence": [],
        "supporting_citations": ["TC-001"],
        "approval_package": {
            "recommended_remediation": "review",
            "risks": ["risk"],
            "impact_and_blast_radius": "unknown",
            "validation_steps": ["validate"],
            "rollback_plan": "restore",
            "human_action_required": "SEND_BACK",
        },
    }


def test_existing_hypothesis_and_report_remain_compatible():
    validated = validate_report(base_report())
    hypothesis = validated.hypotheses_tested[0]
    assert hypothesis.hypothesis_id is None
    assert hypothesis.supporting_evidence == []
    assert hypothesis.contradicting_evidence == []


def test_optional_hypothesis_evidence_fields_are_supported():
    payload = base_report()
    payload["hypotheses_tested"][0].update({
        "hypothesis_id": "H-001",
        "supporting_evidence": ["TC-001", "TC-002"],
        "contradicting_evidence": ["TC-003"],
    })
    hypothesis = validate_report(payload).hypotheses_tested[0]
    assert hypothesis.hypothesis_id == "H-001"
    assert hypothesis.supporting_evidence == ["TC-001", "TC-002"]
    assert hypothesis.contradicting_evidence == ["TC-003"]


@pytest.mark.parametrize("field", ["supporting_evidence", "contradicting_evidence"])
def test_evidence_references_must_use_tc_format(field):
    payload = base_report()
    payload["hypotheses_tested"][0][field] = ["not-an-evidence-id"]
    with pytest.raises(ValidationError):
        validate_report(payload)


def test_evidence_ids_are_not_checked_for_existence_by_schema():
    payload = base_report()
    payload["hypotheses_tested"][0]["supporting_evidence"] = ["TC-999"]
    assert validate_report(payload).hypotheses_tested[0].supporting_evidence == ["TC-999"]


def test_json_round_trip_preserves_new_fields():
    payload = base_report()
    payload["hypotheses_tested"][0].update({
        "hypothesis_id": "H-001",
        "supporting_evidence": ["TC-001"],
        "contradicting_evidence": [],
    })
    model = validate_report(payload)
    restored = validate_report(json.loads(model.model_dump_json()))
    assert restored.model_dump() == model.model_dump()
