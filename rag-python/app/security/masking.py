"""Secret detection and redaction helpers for answers, snippets, and logs."""

import logging
import re
from typing import List, Tuple

_SECRET_PATTERNS: List[Tuple[re.Pattern, str]] = [
    # URL query string secrets (e.g. ?key=AIza... or ?api_key=...)
    (re.compile(r"([?&](?:key|api_key|token|access_token|secret)=)([^&\s\"']+)", re.IGNORECASE), r"\1[REDACTED]"),
    # Well-known API key prefixes
    (re.compile(r"\b(sk-(?:proj-|live-|test-)?[A-Za-z0-9_-]{8,})\b"), r"sk-***[REDACTED]"),
    (re.compile(r"\b(AIza[0-9A-Za-z_-]{16,})\b"), r"AIza***[REDACTED]"),
    (re.compile(r"\b(AQ\.[0-9A-Za-z._-]{16,})\b"), r"AQ.***[REDACTED]"),
    (re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{12,})\b"), r"gh***[REDACTED]"),
    (re.compile(r"\b(AKIA[0-9A-Z]{12,})\b"), r"AKIA***[REDACTED]"),
    (re.compile(r"\b(xox[baprs]-[A-Za-z0-9-]{10,})\b"), r"xox***[REDACTED]"),
    (re.compile(r"\b(whsec_[A-Za-z0-9_-]{8,})\b"), r"whsec_***[REDACTED]"),
    (re.compile(r"\b(sk_live_[A-Za-z0-9_-]{8,})\b"), r"sk_live_***[REDACTED]"),
    # Key/value credential assignments (password=..., api_key: ..., token=...)
    (
        re.compile(
            r"(\b(?:api[_-]?key|password|passwd|secret|client_secret|access_token|auth_token|bearer)\b\s*[:=]\s*['\"]?)([^'\"\s,;\]\)]+)",
            re.IGNORECASE,
        ),
        r"\1[REDACTED]",
    ),
    # Authorization: Bearer <jwt-or-token>
    (re.compile(r"(\bBearer\s+)[A-Za-z0-9._-]{16,}", re.IGNORECASE), r"\1[REDACTED]"),
]


def mask_secrets(text: str) -> str:
    """Redact API keys, passwords, tokens, and credential URL parameters from text."""
    if not text:
        return text
    masked = text
    for pattern, replacement in _SECRET_PATTERNS:
        masked = pattern.sub(replacement, masked)
    return masked


class SecretRedactingLogFilter(logging.Filter):
    """Logging filter that redacts secrets and API keys from every emitted log message."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            rendered = record.getMessage()
            redacted = mask_secrets(rendered)
            if redacted != rendered:
                record.msg = redacted
                record.args = ()
        except Exception:
            pass
        return True
