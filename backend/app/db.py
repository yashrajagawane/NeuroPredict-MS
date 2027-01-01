"""Database engine and transaction-scoped user context."""

from __future__ import annotations

import os
from collections.abc import Generator
from functools import lru_cache
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker


def database_url() -> str | None:
    value = os.getenv("DATABASE_URL", "").strip()
    return value or None


@lru_cache(maxsize=1)
def get_engine() -> Engine | None:
    """Create the pooled application engine when DATABASE_URL is configured."""
    url = database_url()
    if not url:
        return None
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    if make_url(url).username != "neuropredict_ms_app":
        raise RuntimeError("The application requires the restricted neuropredict_ms_app role.")
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=int(os.getenv("NEUROPREDICT_MS_DB_POOL_SIZE", "5")),
        max_overflow=int(os.getenv("NEUROPREDICT_MS_DB_MAX_OVERFLOW", "5")),
        pool_recycle=300,
    )


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session] | None:
    engine = get_engine()
    return sessionmaker(bind=engine, expire_on_commit=False) if engine else None


def get_db_session() -> Generator[Session, None, None]:
    try:
        factory = get_session_factory()
    except Exception as error:
        raise HTTPException(status_code=503, detail="Database service is unavailable.") from error
    if factory is None:
        raise HTTPException(status_code=503, detail="Database service is not configured.")
    with factory() as session:
        try:
            yield session
            session.commit()
        except IntegrityError as error:
            session.rollback()
            raise HTTPException(
                status_code=409,
                detail="The record conflicts with an existing record or database constraint.",
            ) from error
        except Exception:
            session.rollback()
            raise


def set_request_user(session: Session, user_id: str | UUID, is_admin: bool = False) -> None:
    """Set transaction-local values consumed by PostgreSQL RLS policies."""
    session.execute(
        text("SELECT set_config('app.user_id', :user_id, true)"),
        {"user_id": str(user_id)},
    )
    session.execute(
        text("SELECT set_config('app.is_admin', :is_admin, true)"),
        {"is_admin": "true" if is_admin else "false"},
    )
