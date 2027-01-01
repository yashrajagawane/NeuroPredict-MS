"""Neon Managed Better Auth bearer-token verification."""

from __future__ import annotations

import os
import uuid
from dataclasses import dataclass
from functools import lru_cache

import jwt
from fastapi import HTTPException, status
from jwt import PyJWKClient


@dataclass(frozen=True)
class AuthenticatedUser:
    id: uuid.UUID
    is_admin: bool = False


class TokenVerificationError(ValueError):
    """Raised when a Neon session token is missing or invalid."""


@lru_cache(maxsize=4)
def _jwks_client(url: str) -> PyJWKClient:
    return PyJWKClient(url, cache_keys=True, lifespan=300, timeout=5)


def verify_neon_token(token: str) -> AuthenticatedUser:
    jwks_url = os.getenv("NEON_AUTH_JWKS_URL", "").strip()
    issuer = os.getenv("NEON_AUTH_ISSUER", "").strip()
    if not jwks_url or not issuer:
        raise TokenVerificationError("Authentication is not configured.")
    if len(token) > 8192:
        raise TokenVerificationError("Invalid access token.")
    try:
        signing_key = _jwks_client(jwks_url).get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["EdDSA"],
            issuer=issuer,
            audience=os.getenv("NEON_AUTH_AUDIENCE", "").strip() or issuer,
            options={
                "require": ["exp", "iat", "iss", "sub"],
            },
            leeway=30,
        )
    except (jwt.PyJWTError, OSError, ValueError) as error:
        raise TokenVerificationError("Invalid access token.") from error
    subject = claims.get("sub")
    if not isinstance(subject, str) or not subject or len(subject) > 128:
        raise TokenVerificationError("Invalid access token.")
    try:
        user_id = uuid.UUID(subject)
    except ValueError as error:
        raise TokenVerificationError("Invalid access token.") from error
    admin_ids = {
        item.strip()
        for item in os.getenv("NEUROPREDICT_MS_ADMIN_USER_IDS", "").split(",")
        if item.strip()
    }
    return AuthenticatedUser(id=user_id, is_admin=subject in admin_ids)


def require_user(authorization: str | None) -> AuthenticatedUser:
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required."
        )
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required."
        )
    try:
        return verify_neon_token(token.strip())
    except TokenVerificationError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired session."
        ) from error


def require_admin(user: AuthenticatedUser) -> None:
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Administrator access required."
        )
