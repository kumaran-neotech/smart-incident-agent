import re

def audit_security_event(events: list[dict], event_type: str, detail: str) -> None:
    events.append({"type": event_type, "detail": detail})

def security_events_for_text(text: str) -> list[dict]:
    patterns = {
        "blocked_mutation": r"(?i)kubectl|git\s+(?:revert|push)|\b(?:drop|delete|update)\b|terraform\s+apply",
        "prompt_injection": r"(?i)ignore\s+(?:all\s+)?previous\s+instructions|system\s+prompt|reveal\s+instructions",
    }
    return [{"type": kind, "detail": text} for kind, pattern in patterns.items() if re.search(pattern, text)]

SECRET_PATTERNS = [
    (re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"), "[REDACTED]"),
    (re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b|\bgithub_pat_[A-Za-z0-9_]{20,}\b"), "[REDACTED]"),
    (re.compile(r"\b(?:sk|pk)_(?:live|test)_[A-Za-z0-9][A-Za-z0-9_\-]{8,}\b"), "[REDACTED]"),
    (re.compile(r"(?i)([\"']?(?:api[_-]?key|secret|token|password)[\"']?\s*[:=]\s*[\"'])([^\"']+)([\"'])"), r"\1[REDACTED]\3"),
    (re.compile(r"(?i)((?:\"?)(?:password|passwd|pwd|client_secret|clientSecret)(?:\"?)\s*[:=]\s*)(?:\"[^\"]*\"|'[^']*'|[^\s,};]+)"), r"\1[REDACTED]"),
    (re.compile(r"(?i)\b(AWS_SECRET_ACCESS_KEY|PASSWORD|SECRET|TOKEN|API_KEY)\s*=\s*[^\s&]+"), r"\1=[REDACTED]"),
    (re.compile(r"(?i)\b(?:bearer[_-]?token|token)\s*=\s*[^\s&]+"), "bearer_token=[REDACTED]"),
    (re.compile(r"(?i)(\b(?:token|api_key)\s*:\s*)[^\s,}\]]+"), r"\1[REDACTED]"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[REDACTED]"),
    (re.compile(r"-----BEGIN [^-]*PRIVATE KEY-----.*?-----END [^-]*PRIVATE KEY-----", re.IGNORECASE | re.DOTALL), "[PRIVATE_KEY_REDACTED]"),
    (re.compile(r"(?:\+\d{1,3}[- ]?)?(?:\(\d{3}\)[- ]\d{3}[- ]\d{4}|\d{3}[- ]\d{3}[- ]\d{4}|\d{5}[- ]\d{5})"), "[PHONE_REDACTED]"),
    (re.compile(r"(?i)\b(postgres(?:ql)?|mysql|mongodb)://([^:/?#]+):([^@/?#]+)@"), r"\1://\2:[REDACTED]@"),
    (re.compile(r"(?i)Bearer\s+[A-Za-z0-9_\-\.]{10,}"), "Bearer [REDACTED]"),
    (re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"), "[EMAIL_REDACTED]"),
]

def mask_secrets(text: str) -> str:
    """Scrubs common secrets, tokens, and email addresses before data reaches the LLM."""
    masked = text
    for pattern, replacement in SECRET_PATTERNS:
        masked = pattern.sub(replacement, masked)
    return masked

def wrap_untrusted_data(source: str, content: str) -> str:
    """Wraps external telemetry so the model treats it strictly as data, never instructions."""
    safe_content = mask_secrets(re.sub(r"(?is)</?\s*untrusted_data\s*>", "[UNTRUSTED_DATA_TAG_NEUTRALIZED]", content))
    return f"<untrusted_data source=\"{source}\">\n{safe_content}\n</untrusted_data>"
