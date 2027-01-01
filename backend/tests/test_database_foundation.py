from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
from backend.app.db import database_url, get_engine, get_session_factory
from backend.app.models import Base, ModelRegistry, Patient, Prediction, Visit
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable

ROOT = Path(__file__).resolve().parents[2]


def test_owner_connection_is_rejected_for_runtime(monkeypatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://neuropredict_ms_owner@localhost/test")
    get_engine.cache_clear()
    try:
        with pytest.raises(RuntimeError, match="restricted"):
            get_engine()
    finally:
        get_engine.cache_clear()


def test_database_url_is_not_required_for_model_only_import(monkeypatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    get_engine.cache_clear()
    get_session_factory.cache_clear()
    try:
        assert database_url() is None
        assert get_engine() is None
        assert get_session_factory() is None
    finally:
        get_engine.cache_clear()
        get_session_factory.cache_clear()


def test_schema_contains_the_four_application_tables_and_owner_constraints() -> None:
    assert set(Base.metadata.tables) == {"patients", "visits", "predictions", "model_registry"}
    assert any(fk.target_fullname == "neon_auth.user.id" for fk in Patient.__table__.foreign_keys)
    assert any(
        fk.target_fullname == "neon_auth.user.id" for fk in ModelRegistry.__table__.foreign_keys
    )
    assert any(
        constraint.name == "uq_visits_patient_number" for constraint in Visit.__table__.constraints
    )
    assert "input_snapshot" in Prediction.__table__.columns
    assert {"model_sha256", "preprocessing_sha256", "model_version"}.issubset(
        Prediction.__table__.columns.keys()
    )


def test_prediction_json_fields_compile_as_jsonb_for_postgresql() -> None:
    sql = str(CreateTable(Prediction.__table__).compile(dialect=postgresql.dialect()))
    assert "input_snapshot JSONB NOT NULL" in sql


def test_alembic_offline_sql_includes_schema_and_rls_policies() -> None:
    environment = os.environ.copy()
    environment["DATABASE_URL_DIRECT"] = "postgresql+psycopg://test:test@localhost/testdb"
    command = [sys.executable, "-m", "alembic", "upgrade", "head", "--sql"]
    result = subprocess.run(
        command, cwd=ROOT, env=environment, capture_output=True, text=True, check=True
    )
    sql = result.stdout
    assert "CREATE TABLE patients" in sql
    assert "CREATE TABLE visits" in sql
    assert "CREATE TABLE model_registry" in sql
    assert "CREATE TABLE predictions" in sql
    assert "ENABLE ROW LEVEL SECURITY" in sql
    assert "current_setting('app.user_id', true)" in sql
