from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import httpx
import jwt
import pytest
from backend.app import auth
from backend.app.main import app
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


class _SigningKey:
    def __init__(self, key) -> None:
        self.key = key


def _token(
    private_key: Ed25519PrivateKey,
    *,
    issuer: str,
    subject: str = "550e8400-e29b-41d4-a716-446655440000",
    expired: bool = False,
    audience: str | None = None,
) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "iss": issuer,
            "aud": audience or issuer,
            "sub": subject,
            "iat": now - timedelta(minutes=1),
            "exp": now - timedelta(minutes=2) if expired else now + timedelta(minutes=4),
        },
        private_key,
        algorithm="EdDSA",
        headers={"kid": "local-test-key"},
    )


def _use_local_key(monkeypatch, public_key) -> None:
    monkeypatch.setenv("NEON_AUTH_JWKS_URL", "https://auth.invalid/jwks")
    monkeypatch.setenv("NEON_AUTH_ISSUER", "https://auth.invalid")
    monkeypatch.setattr(
        auth,
        "_jwks_client",
        lambda _url: type(
            "FakeJwks",
            (),
            {"get_signing_key_from_jwt": lambda self, _token: _SigningKey(public_key)},
        )(),
    )


def test_valid_neon_token_returns_subject_and_admin_flag(monkeypatch) -> None:
    private_key = Ed25519PrivateKey.generate()
    _use_local_key(monkeypatch, private_key.public_key())
    subject = "550e8400-e29b-41d4-a716-446655440000"
    monkeypatch.setenv("NEUROPREDICT_MS_ADMIN_USER_IDS", subject)
    token = _token(private_key, issuer="https://auth.invalid", subject=subject)

    user = auth.verify_neon_token(token)

    assert user.id == uuid.UUID(subject)
    assert user.is_admin is True


@pytest.mark.parametrize(
    ("issuer", "subject", "expired"),
    [
        ("https://wrong.invalid", "550e8400-e29b-41d4-a716-446655440000", False),
        ("https://auth.invalid", "550e8400-e29b-41d4-a716-446655440000", True),
        ("https://auth.invalid", "", False),
    ],
)
def test_invalid_token_claims_are_rejected(monkeypatch, issuer, subject, expired) -> None:
    private_key = Ed25519PrivateKey.generate()
    _use_local_key(monkeypatch, private_key.public_key())
    token = _token(private_key, issuer=issuer, subject=subject, expired=expired)

    with pytest.raises(auth.TokenVerificationError):
        auth.verify_neon_token(token)


def test_token_with_wrong_audience_is_rejected(monkeypatch) -> None:
    private_key = Ed25519PrivateKey.generate()
    _use_local_key(monkeypatch, private_key.public_key())
    token = _token(
        private_key,
        issuer="https://auth.invalid",
        audience="https://other.invalid",
    )

    with pytest.raises(auth.TokenVerificationError):
        auth.verify_neon_token(token)


def test_auth_is_not_implicitly_enabled_without_branch_jwks(monkeypatch) -> None:
    monkeypatch.delenv("NEON_AUTH_JWKS_URL", raising=False)
    monkeypatch.delenv("NEON_AUTH_ISSUER", raising=False)

    with pytest.raises(auth.TokenVerificationError, match="not configured"):
        auth.verify_neon_token("not-a-token")


def test_bearer_header_is_required() -> None:
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as error:
        auth.require_user(None)
    assert error.value.status_code == 401


def test_non_admin_is_rejected() -> None:
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as error:
        auth.require_admin(auth.AuthenticatedUser(uuid.uuid4(), False))
    assert error.value.status_code == 403


def test_unsupported_token_algorithm_is_rejected(monkeypatch) -> None:
    private_key = Ed25519PrivateKey.generate()
    _use_local_key(monkeypatch, private_key.public_key())
    token = jwt.encode(
        {
            "iss": "https://auth.invalid",
            "aud": "https://auth.invalid",
            "sub": "550e8400-e29b-41d4-a716-446655440000",
            "iat": 1,
            "exp": 2_000_000_000,
        },
        "test-hmac-key-that-is-at-least-32-bytes-long",
        algorithm="HS256",
        headers={"kid": "local-test-key"},
    )

    with pytest.raises(auth.TokenVerificationError):
        auth.verify_neon_token(token)


@pytest.mark.anyio
async def test_owned_api_routes_require_a_bearer_token() -> None:
    paths = [
        "/api/v1/me",
        "/api/v1/patients",
        "/api/v1/patients/00000000-0000-0000-0000-000000000001/visits",
        "/api/v1/patients/00000000-0000-0000-0000-000000000001/predictions",
        "/api/v1/predictions",
        "/api/v1/models",
        "/api/v1/health/workspace",
    ]
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        for path in paths:
            response = await client.get(path)
            assert response.status_code == 401


@pytest.mark.anyio
async def test_model_admin_actions_require_authentication() -> None:
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        for path in ("/api/v1/models/example/activate", "/api/v1/models/example/deactivate"):
            assert (await client.patch(path)).status_code == 401
        assert (
            await client.post("/api/v1/models/register-current", json={"activate": True})
        ).status_code == 401
