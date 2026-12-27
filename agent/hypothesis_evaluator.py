"""Deterministic, evidence-grounded hypothesis evaluation."""
import re
from typing import Dict, Iterable, List, Literal, Mapping, Sequence, Optional

from pydantic import BaseModel, ConfigDict, Field

from agent.evidence_model import EvidenceRecord, normalize_evidence
from agent.report_schema import Hypothesis

HypothesisEvaluationStatus = Literal["CONFIRMED", "REFUTED", "INCONCLUSIVE"]


class CandidateHypothesis(BaseModel):
    """A hypothesis candidate and its claimed evidence references."""

    model_config = ConfigDict(extra="forbid")

    hypothesis_id: str | None = Field(default=None, min_length=1)
    hypothesis: str = Field(min_length=1)
    supporting_evidence: List[str] = Field(default_factory=list)
    contradicting_evidence: List[str] = Field(default_factory=list)
    falsification_check: str | None = None
    disproof_tool_call: str | None = None


class HypothesisEvaluation(BaseModel):
    """The deterministic result of evaluating one candidate hypothesis."""

    model_config = ConfigDict(extra="forbid")

    status: HypothesisEvaluationStatus
    supporting_evidence: List[str] = Field(default_factory=list)
    contradicting_evidence: List[str] = Field(default_factory=list)
    invalid_evidence_ids: List[str] = Field(default_factory=list)
    evidence_roles: Dict[str, str] = Field(default_factory=dict)
    confidence_impact: float
    rationale: str = Field(min_length=1)
    hypothesis_id: str | None = None
    hypothesis: str = Field(min_length=1)
    falsification_check: Optional[str] = None
    disproof_tool_call: Optional[str] = None

    def to_hypothesis(self) -> Hypothesis:
        """Convert the evaluation to the backward-compatible report model."""
        references = self.supporting_evidence + self.contradicting_evidence
        evidence = ", ".join(f"[{evidence_id}]" for evidence_id in references)
        return Hypothesis(
            hypothesis_id=self.hypothesis_id,
            hypothesis=self.hypothesis,
            status=self.status,
            evidence=evidence or self.rationale,
            supporting_evidence=self.supporting_evidence,
            contradicting_evidence=self.contradicting_evidence,
            falsification_check=self.falsification_check,
            disproof_tool_call=self.disproof_tool_call,
        )


_EVIDENCE_ID = re.compile(r"^TC-\d{3}$")


def _unique(values: Sequence[str]) -> List[str]:
    return list(dict.fromkeys(values))


def _candidate(value: CandidateHypothesis | Mapping[str, object]) -> CandidateHypothesis:
    if isinstance(value, CandidateHypothesis):
        return value
    return CandidateHypothesis.model_validate(value)


def evaluate_hypothesis(
    candidate: CandidateHypothesis | Mapping[str, object],
    evidence: Iterable[Dict[str, object]] | Iterable[EvidenceRecord],
) -> HypothesisEvaluation:
    """Evaluate one candidate against normalized, recorded evidence."""
    candidate = _candidate(candidate)
    raw_evidence = list(evidence)
    records = normalize_evidence(raw_evidence) if not all(isinstance(item, EvidenceRecord) for item in raw_evidence) else raw_evidence
    evidence_by_id = {record.evidence_id: record for record in records}

    supporting = _unique(candidate.supporting_evidence)
    contradicting = _unique(candidate.contradicting_evidence)
    all_ids = _unique(supporting + contradicting)
    invalid = [evidence_id for evidence_id in all_ids if not _EVIDENCE_ID.fullmatch(evidence_id) or evidence_id not in evidence_by_id]
    valid_supporting = [evidence_id for evidence_id in supporting if evidence_id not in invalid]
    valid_contradicting = [evidence_id for evidence_id in contradicting if evidence_id not in invalid]
    roles = {evidence_id: evidence_by_id[evidence_id].evidence_class for evidence_id in valid_supporting + valid_contradicting}

    support_classes = {roles[evidence_id] for evidence_id in valid_supporting}
    has_support = bool(valid_supporting)
    has_contradiction = bool(valid_contradicting)
    historical_only = has_support and support_classes == {"HISTORICAL"}

    if has_support and has_contradiction:
        status, impact, rationale = "INCONCLUSIVE", 0.0, "Supporting and contradicting evidence conflict."
    elif historical_only:
        status, impact, rationale = "INCONCLUSIVE", 0.0, "Historical evidence alone cannot confirm a hypothesis."
    elif has_contradiction:
        status, impact, rationale = "REFUTED", -1.0, "Contradicting evidence is present without valid supporting evidence."
    elif has_support:
        status, impact, rationale = "CONFIRMED", 1.0, "Direct or supporting evidence supports the hypothesis."
    else:
        status, impact, rationale = "INCONCLUSIVE", 0.0, "No valid evidence supports or contradicts the hypothesis."

    return HypothesisEvaluation(
        hypothesis_id=candidate.hypothesis_id,
        hypothesis=candidate.hypothesis,
        status=status,
        supporting_evidence=valid_supporting,
        contradicting_evidence=valid_contradicting,
        invalid_evidence_ids=invalid,
        evidence_roles=roles,
        confidence_impact=impact,
        rationale=rationale,
        falsification_check=candidate.falsification_check,
        disproof_tool_call=candidate.disproof_tool_call,
    )


def evaluate_hypotheses(
    candidates: Iterable[CandidateHypothesis | Mapping[str, object]],
    evidence: Iterable[Dict[str, object]] | Iterable[EvidenceRecord],
) -> List[HypothesisEvaluation]:
    """Evaluate candidates in input order against the same evidence set."""
    evidence_list = list(evidence)
    return [evaluate_hypothesis(candidate, evidence_list) for candidate in candidates]
