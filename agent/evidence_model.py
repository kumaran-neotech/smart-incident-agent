"""Typed, masked normalization of the platform's recorded evidence."""

from datetime import datetime
from typing import Any, Dict, Iterable, List, Literal, Optional

from pydantic import BaseModel, ConfigDict

from agent.evidence_validator import classify_evidence
from tools.guardrails import mask_secrets

EvidenceClass = Literal["DIRECT", "SUPPORTING", "HISTORICAL"]


class EvidenceRecord(BaseModel):
    """A safe internal representation of one recorded tool result."""

    model_config = ConfigDict(extra="forbid")

    evidence_id: str
    tool: str
    evidence_class: EvidenceClass
    timestamp: Optional[str] = None
    arguments: Dict[str, Any]
    content: Any


def _mask_value(value: Any) -> Any:
    """Recursively mask strings while retaining the original data shape."""
    if isinstance(value, str):
        return mask_secrets(value)
    if isinstance(value, list):
        return [_mask_value(item) for item in value]
    if isinstance(value, dict):
        return {key: _mask_value(item) for key, item in value.items()}
    return value


def _timestamp(item: Dict[str, Any], content: Any) -> Optional[str]:
    """Return an existing timestamp only; never synthesize one."""
    candidate = item.get("timestamp")
    if candidate is None and isinstance(content, dict):
        candidate = content.get("timestamp", content.get("ts"))
    if isinstance(candidate, (str, int, float)):
        return str(candidate)
    if isinstance(candidate, datetime):
        return candidate.isoformat()
    return None


def normalize_evidence(raw_evidence: Iterable[Dict[str, Any]] | None) -> List[EvidenceRecord]:
    """Normalize valid recorded evidence and skip malformed entries safely.

    Entries without a real tool-call ID or tool name are ignored. IDs are copied
    exactly and are never generated here. Content is masked again defensively,
    even though ReadOnlyPlatformTools already stores masked evidence.
    """
    if raw_evidence is None:
        return []

    records: List[EvidenceRecord] = []
    for item in raw_evidence:
        if not isinstance(item, dict):
            continue
        evidence_id = item.get("tool_call_id")
        tool = item.get("tool")
        if not isinstance(evidence_id, str) or not evidence_id:
            continue
        if not isinstance(tool, str) or not tool:
            continue
        content = _mask_value(item.get("data"))
        arguments = _mask_value(item.get("arguments", {}))
        if not isinstance(arguments, dict):
            arguments = {}
        try:
            records.append(EvidenceRecord(
                evidence_id=evidence_id,
                tool=tool,
                evidence_class=classify_evidence(tool),
                timestamp=_timestamp(item, content),
                arguments=arguments,
                content=content,
            ))
        except Exception:
            # A malformed record must not prevent other evidence from being used.
            continue
    return records
