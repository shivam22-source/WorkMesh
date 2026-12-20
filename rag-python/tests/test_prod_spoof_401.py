"""Verify AUTH_MODE=prod rejects spoofed X-User-Id headers with 401 and accepts valid JWTs."""

from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient

from app.common.config import get_settings
from app.main import create_app


def test_prod_mode_rejects_spoofed_x_user_id_with_401(monkeypatch):
    secret = "test_prod_jwt_secret_at_least_32_characters_long"
    monkeypatch.setenv("AUTH_MODE", "prod")
    monkeypatch.setenv("JWT_SECRET", secret)
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    get_settings.cache_clear()
    try:
        app = create_app()
        client = TestClient(app)

        resp = client.post(
            "/api/v1/ask",
            headers={"X-User-Id": "exec_01", "X-User-Groups": "group_executives"},
            json={"question": "Hello"},
        )
        assert resp.status_code == 401

        now = datetime.now(timezone.utc)
        token = jwt.encode(
            {
                "sub": "employee_42",
                "role": "ENGINEER",
                "groups": ["group_engineering"],
                "iat": int(now.timestamp()),
                "exp": int((now + timedelta(minutes=5)).timestamp()),
            },
            secret,
            algorithm="HS256",
        )
        ok_resp = client.post(
            "/api/v1/ask",
            headers={"Authorization": f"Bearer {token}"},
            json={"question": "Hello"},
        )
        assert ok_resp.status_code == 200
        assert ok_resp.json()["status"] == "ANSWERED"
    finally:
        get_settings.cache_clear()
