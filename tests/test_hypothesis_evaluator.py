import pytest

from agent.hypothesis_evaluator import CandidateHypothesis, evaluate_hypothesis, evaluate_hypotheses


def evidence(*tools):
    return [{"tool_call_id": f"TC-{index:03d}", "tool": tool, "data": {}}
            for index, tool in enumerate(tools, 1)]


def candidate(**changes):
    value = {"hypothesis_id": "H-001", "hypothesis": "field mismatch",
             "supporting_evidence": [], "contradicting_evidence": []}
    value.update(changes)
    return CandidateHypothesis.model_validate(value)


def test_direct_or_supporting_evidence_confirms():
    result = evaluate_hypothesis(candidate(supporting_evidence=["TC-001", "TC-002"]), evidence("query_logs", "get_pipeline_config"))
    assert result.status == "CONFIRMED"
    assert result.evidence_roles == {"TC-001": "DIRECT", "TC-002": "SUPPORTING"}
    assert result.to_hypothesis().status == "CONFIRMED"


def test_contradicting_only_evidence_refutes():
    result = evaluate_hypothesis(candidate(contradicting_evidence=["TC-001"]), evidence("query_logs"))
    assert result.status == "REFUTED"


@pytest.mark.parametrize("changes", [
    {"supporting_evidence": ["TC-001"], "contradicting_evidence": ["TC-002"]},
    {"supporting_evidence": ["TC-001"]},
    {"supporting_evidence": ["TC-999"]},
])
def test_inconclusive_cases(changes):
    tools = ("query_logs", "search_past_incidents") if "TC-002" in changes.get("contradicting_evidence", []) else ("search_past_incidents",)
    result = evaluate_hypothesis(candidate(**changes), evidence(*tools))
    assert result.status == "INCONCLUSIVE"


def test_invalid_ids_are_filtered_and_reported():
    result = evaluate_hypothesis(candidate(supporting_evidence=["TC-001", "TC-999", "bad-id"]), evidence("query_logs"))
    assert result.supporting_evidence == ["TC-001"]
    assert result.invalid_evidence_ids == ["TC-999", "bad-id"]


def test_evaluation_is_deterministic_and_deduplicates_ids():
    first = evaluate_hypothesis(candidate(supporting_evidence=["TC-001", "TC-001"]), evidence("query_logs"))
    second = evaluate_hypothesis(candidate(supporting_evidence=["TC-001", "TC-001"]), evidence("query_logs"))
    assert first.model_dump() == second.model_dump()
    assert first.supporting_evidence == ["TC-001"]
