"""Strict-but-extensible validation models for investigation reports."""
import re
from typing import List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator

Verdict = Literal["REAL_INCIDENT", "FALSE_ALARM", "INSUFFICIENT_EVIDENCE"]
Severity = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL", "UNKNOWN"]
HypothesisStatus = Literal["CONFIRMED", "REFUTED", "INCONCLUSIVE"]
HumanAction = Literal["APPROVE", "REJECT", "SEND_BACK"]

class TimelineEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")
    timestamp: str
    event: str = Field(min_length=1)
    citation: str = Field(min_length=1)

class Hypothesis(BaseModel):
    model_config = ConfigDict(extra="forbid")
    hypothesis: str = Field(min_length=1)
    status: HypothesisStatus
    evidence: str = Field(min_length=1)
    # Optional extensions preserve compatibility with existing Gemini/fallback reports.
    hypothesis_id: Optional[str] = Field(default=None, min_length=1)
    supporting_evidence: List[str] = Field(default_factory=list)
    contradicting_evidence: List[str] = Field(default_factory=list)
    falsification_check: Optional[str] = None
    disproof_tool_call: Optional[str] = None

    @field_validator("supporting_evidence", "contradicting_evidence")
    @classmethod
    def evidence_ids_are_well_formed(cls, values):
        for value in values:
            if not re.fullmatch(r"TC-\d{3}", value):
                raise ValueError("evidence references must use the TC-xxx format")
        return values

class ProposedChanges(BaseModel):
    model_config = ConfigDict(extra="forbid")
    target_repo: str = Field(min_length=1)
    target_file: str = Field(min_length=1)
    proposed_diff: str = Field(min_length=1)
    impacted_components: List[str] = Field(default_factory=list)

class EvidenceClaim(BaseModel):
    model_config = ConfigDict(extra="forbid")
    claim: str = Field(min_length=1)
    tool_call_id: str = Field(pattern=r"^TC-\d{3}$")
    quoted_excerpt: str = Field(min_length=1)

class ApprovalPackage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    recommended_remediation: str = Field(min_length=1)
    risks: List[str] = Field(min_length=1)
    impact_and_blast_radius: str = Field(min_length=1)
    validation_steps: List[str] = Field(min_length=1)
    rollback_plan: str = Field(min_length=1)
    human_action_required: HumanAction
    proposed_changes: Optional[ProposedChanges] = None

class InvestigationReport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    is_real_incident: Optional[bool]
    verdict: Verdict
    failure_domain: str = Field(min_length=1)
    severity: Severity
    timeline: List[TimelineEntry]
    hypotheses_tested: List[Hypothesis]
    root_cause: str = Field(min_length=1)
    causal_chain: List[str] = Field(min_length=1)
    confidence: Optional[float]
    confidence_rationale: str = Field(min_length=1)
    missing_evidence: List[str]
    supporting_citations: List[str]
    approval_package: ApprovalPackage
    first_affected_component: Optional[str] = None
    severity_justification: Optional[str] = None
    evidence_claims: Optional[List[EvidenceClaim]] = None
    grouped_alerts: Optional[List[dict]] = None
    upstream_impact: Optional[str] = None
    downstream_impact: Optional[str] = None

    @field_validator("confidence")
    @classmethod
    def confidence_range(cls, value):
        if value is not None and not 0.0 <= value <= 1.0:
            raise ValueError("confidence must be between 0 and 1")
        return value

def validate_report(payload: dict) -> InvestigationReport:
    """Validate the common report shape used by Gemini and fallback."""
    return InvestigationReport.model_validate(payload)
