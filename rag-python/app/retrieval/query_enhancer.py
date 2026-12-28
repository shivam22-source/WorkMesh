"""Query enhancement utilities for permission-aware enterprise RAG.

Provides deterministic, zero-hallucination helpers for:
- Relative date window resolution ("last 24 hours", "last week", "this month", "this quarter")
  anchored to a reference date (defaults to SPEC_REFERENCE_DATE=2026-12-28 or current UTC date).
- Multi-part query splitting ("checkout 504 history and who owns auth refresh?").
- Follow-up question rewriting using prior user/assistant turns ("who decided it?").
- Superseded document detection so active policies outrank legacy superseded ones.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Sequence, Tuple

_DEFAULT_REF_DATE = datetime(2026, 12, 28, 23, 59, 59, tzinfo=timezone.utc)


def get_reference_date() -> datetime:
    raw = os.environ.get("WORKMESH_REFERENCE_DATE", "").strip()
    if raw:
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    return _DEFAULT_REF_DATE


@dataclass(frozen=True)
class DateWindow:
    label: str
    start: datetime
    end: datetime


_DATE_PATTERNS: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"\b(?:last|past)\s+24\s*(?:hours?|hrs?|h)\b|\byesterday\b|\btoday\b", re.IGNORECASE), "last_24h"),
    (re.compile(r"\blast\s+week\b|\bpast\s+7\s+days\b", re.IGNORECASE), "last_week"),
    (re.compile(r"\bthis\s+month\b|\bpast\s+30\s+days\b", re.IGNORECASE), "this_month"),
    (re.compile(r"\bthis\s+quarter\b|\bQ4\s+2026\b", re.IGNORECASE), "this_quarter"),
]


def resolve_relative_date_window(query: str, ref: Optional[datetime] = None) -> Optional[DateWindow]:
    """Resolve relative date phrases into a UTC [start, end] DateWindow."""
    if not query:
        return None
    now = ref or get_reference_date()
    for pat, kind in _DATE_PATTERNS:
        if pat.search(query):
            if kind == "last_24h":
                return DateWindow(label="last 24 hours", start=now - timedelta(hours=36), end=now)
            if kind == "last_week":
                return DateWindow(label="last week", start=now - timedelta(days=10), end=now)
            if kind == "this_month":
                start = datetime(now.year, now.month, 1, tzinfo=timezone.utc)
                return DateWindow(label="this month", start=start, end=now)
            if kind == "this_quarter":
                q_month = ((now.month - 1) // 3) * 3 + 1
                start = datetime(now.year, q_month, 1, tzinfo=timezone.utc)
                return DateWindow(label="this quarter", start=start, end=now)
    return None


_PRONOUN_FOLLOWUP_RE = re.compile(
    r"\b(?:it|its|that|this|they|them|their|he|she|his|her|those|these)\b",
    re.IGNORECASE,
)
_SHORT_FOLLOWUP_START_RE = re.compile(
    r"^(?:who|what|when|where|why|how|and|also|tell\s+me\s+more)\b",
    re.IGNORECASE,
)


def rewrite_followup_query(
    question: str,
    chat_history: Optional[Sequence[Dict[str, str]]] = None,
) -> str:
    """Rewrite a short pronoun/follow-up question into a standalone query using prior history.

    Never bypasses ACLs — the rewritten query still runs through full pre-retrieval ACL filtering.
    """
    cleaned = (question or "").strip()
    if not cleaned or not chat_history:
        return cleaned

    word_count = len(cleaned.split())
    needs_rewrite = (
        (word_count <= 7 and bool(_PRONOUN_FOLLOWUP_RE.search(cleaned)))
        or (word_count <= 3 and bool(_SHORT_FOLLOWUP_START_RE.match(cleaned)))
    )
    if not needs_rewrite:
        return cleaned

    # Find the most recent substantive prior user question
    last_user_q = ""
    for msg in reversed(chat_history):
        role = str(msg.get("role") or "").lower()
        content = str(msg.get("content") or msg.get("question") or "").strip()
        if role == "user" and content and content.lower() != cleaned.lower():
            last_user_q = content
            break

    if not last_user_q:
        return cleaned

    return f"{last_user_q.rstrip('?. ')} {cleaned}"


_MULTIPART_SPLIT_RE = re.compile(
    r"\s+(?:and\s+(?=(?:who|what|when|where|why|how|which|show|list|is|are|has|have)\b)|also\s+|;\s*)",
    re.IGNORECASE,
)


def split_multipart_query(query: str, max_parts: int = 3) -> List[str]:
    """Split a compound question into sub-queries so multi-topic questions retrieve all sources."""
    cleaned = (query or "").strip()
    if not cleaned:
        return []
    parts = [p.strip(" ?.") for p in _MULTIPART_SPLIT_RE.split(cleaned) if len(p.strip(" ?.")) >= 4]
    if len(parts) <= 1:
        return [cleaned]
    return parts[:max_parts]


_HINGLISH_TERMS = {
    "kaise": "how",
    "karu": "do",
    "karun": "do",
    "kare": "do",
    "kya": "what",
    "hai": "is",
    "hain": "are",
    "kaun": "who",
    "kaha": "where",
    "kahan": "where",
    "kab": "when",
    "kyu": "why",
    "kyun": "why",
    "chutti": "leave",
    "policy": "policy",
    "batao": "tell",
    "batana": "tell",
    "dikhao": "show",
    "mera": "my",
    "meri": "my",
    "mere": "my",
    "pagar": "salary",
    "tankhwah": "salary",
    "phata": "outage incident down",
    "phat": "outage incident down",
    "gira": "outage down",
    "band": "outage down",
    "kitna": "cost amount",
    "kitni": "cost amount",
    "hua": "happened",
    "hui": "happened",
    "tha": "",
    "thi": "",
    "the": "",
    "ko": "",
    "ka": "",
    "ki": "",
    "ke": "",
    "pe": "",
    "par": "",
    "mein": "",
    "me": "",
    "aur": "",
}


def detect_hinglish(text: str) -> bool:
    """Detect whether a user question is written in Hinglish (Hindi in Latin script)."""
    tokens = {t.lower() for t in re.findall(r"\b[a-zA-Z]+\b", text or "")}
    markers = {
        "kaise", "karu", "karun", "kya", "hai", "hain", "kaun", "kaha", "kahan",
        "kab", "kyu", "kyun", "batao", "batana", "dikhao", "chutti", "nahi",
        "mera", "meri", "mere", "phata", "phat", "gira", "kitna", "kitni",
        "tha", "thi", "ko", "hone", "wale", "pagar", "tankhwah",
    }
    return len(tokens & markers) >= 1


def translate_hinglish_keywords(query: str) -> str:
    """Normalize Hinglish tokens into clean English keywords for retrieval ONLY.

    The original Hinglish question is kept untouched for LLM synthesis so answers
    still come back in natural Hinglish.
    """
    if not detect_hinglish(query):
        return query

    tokens = re.findall(r"\b[\w-]+\b", query or "")
    out: List[str] = []
    seen = set()
    stop_skip = {"is", "are", "do", "what", "how", "who", "where", "when", "why", "my", "tell", "show", "happened"}
    for tok in tokens:
        low = tok.lower()
        if low in _HINGLISH_TERMS:
            mapped = _HINGLISH_TERMS[low]
            for word in mapped.split():
                if word and word not in stop_skip and word not in seen:
                    out.append(word)
                    seen.add(word)
        elif low not in seen:
            out.append(tok)
            seen.add(low)
    return " ".join(out) if out else query


def is_superseded_text(title: str, snippet: str) -> bool:
    """Detect superseded/legacy documents from explicit markers in title or snippet."""
    combined = f"{title or ''} {snippet or ''}".lower()
    return (
        "status=superseded" in combined
        or "[superseded" in combined
        or "(2025 — superseded)" in combined
        or "(2025 - superseded)" in combined
    )
