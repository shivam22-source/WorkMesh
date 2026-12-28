"""Unit tests for secret masking, log redaction, date windows, follow-up rewriting, and multipart splitting."""

from datetime import datetime, timezone

from app.retrieval.query_enhancer import (
    detect_hinglish,
    is_superseded_text,
    resolve_relative_date_window,
    rewrite_followup_query,
    split_multipart_query,
    translate_hinglish_keywords,
)
from app.security.masking import mask_secrets


def test_mask_secrets_redacts_api_keys_and_urls():
    raw = (
        "Key sk-demoFakeSecretKey9876543210 leaked in #backend; "
        "URL https://api.example.com/gen?key=AIzaSySecretKey1234567890&x=1; "
        "password=supersecretpass"
    )
    masked = mask_secrets(raw)
    assert "sk-demoFakeSecretKey9876543210" not in masked
    assert "AIzaSySecretKey1234567890" not in masked
    assert "supersecretpass" not in masked
    assert "[REDACTED]" in masked


def test_relative_date_window_resolution():
    ref = datetime(2026, 12, 28, 23, 59, 59, tzinfo=timezone.utc)
    w24 = resolve_relative_date_window("What changed in prod in the last 24 hours?", ref=ref)
    assert w24 is not None and w24.label == "last 24 hours"

    w_week = resolve_relative_date_window("Summarize last week's Sev1", ref=ref)
    assert w_week is not None and w_week.label == "last week"

    w_q = resolve_relative_date_window("What's slipping this quarter?", ref=ref)
    assert w_q is not None and w_q.label == "this quarter"
    assert w_q.start.month == 10


def test_followup_rewriter_and_multipart_splitter():
    rewritten = rewrite_followup_query(
        "Who decided it?",
        [{"role": "user", "content": "Why payments Kafka?"}],
    )
    assert "Why payments Kafka" in rewritten
    assert "Who decided it?" in rewritten

    parts = split_multipart_query("checkout 504 history and who owns auth refresh?")
    assert len(parts) == 2
    assert "checkout 504" in parts[0]
    assert "auth refresh" in parts[1]


def test_hinglish_and_superseded_helpers():
    assert detect_hinglish("leave kaise apply karu?") is True
    assert "leave" in translate_hinglish_keywords("chutti kaise apply karu?")
    assert "salary" in translate_hinglish_keywords("pagar kitni hai?")
    assert is_superseded_text("Leave Policy (2025 — SUPERSEDED)", "") is True
    assert is_superseded_text("Leave Policy (Current — 2026)", "status=active") is False
