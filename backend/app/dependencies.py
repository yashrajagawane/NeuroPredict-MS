"""FastAPI dependencies for authenticated, RLS-scoped database access."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.auth import AuthenticatedUser, require_user
from backend.app.db import get_db_session, set_request_user


def authenticated_user(
    authorization: Annotated[str | None, Header()] = None,
) -> AuthenticatedUser:
    return require_user(authorization)


def user_scoped_session(
    user: Annotated[AuthenticatedUser, Depends(authenticated_user)],
    session: Annotated[Session, Depends(get_db_session)],
) -> Session:
    try:
        set_request_user(session, user.id, user.is_admin)
    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is unavailable.",
        ) from error
    return session


CurrentUser = Annotated[AuthenticatedUser, Depends(authenticated_user)]
UserSession = Annotated[Session, Depends(user_scoped_session)]
