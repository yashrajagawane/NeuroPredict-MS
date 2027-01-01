from __future__ import annotations

import os
import re
import subprocess
import sys
import uuid
from pathlib import Path

import pytest
from backend.app.db import set_request_user
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

ROOT = Path(__file__).resolve().parents[2]
TEST_URL = os.getenv("NEUROPREDICT_TEST_DATABASE_URL", "").strip()

pytestmark = pytest.mark.skipif(not TEST_URL, reason="PostgreSQL integration URL is not configured")


def _assert_local_test_url(url: str) -> None:
    safe_url = re.sub(r"://[^/@]+@", "://redacted@", url)
    if not ("@localhost" in safe_url or "@127.0.0.1" in safe_url):
        raise RuntimeError("PostgreSQL RLS tests only run against a local test service.")
    database = safe_url.rsplit("/", 1)[-1].split("?", 1)[0]
    if "test" not in database.lower():
        raise RuntimeError("PostgreSQL RLS tests require a database name containing 'test'.")


def test_migration_and_owner_rls_isolation() -> None:
    _assert_local_test_url(TEST_URL)
    engine = create_engine(TEST_URL, pool_pre_ping=True, pool_size=1, max_overflow=0)
    role = f"np_test_{uuid.uuid4().hex[:10]}"
    try:
        with engine.begin() as connection:
            connection.execute(text("CREATE SCHEMA IF NOT EXISTS neon_auth"))
            connection.execute(
                text('CREATE TABLE IF NOT EXISTS neon_auth."user" (id uuid PRIMARY KEY)')
            )
            connection.execute(text(f'CREATE ROLE "{role}" NOLOGIN NOSUPERUSER NOBYPASSRLS'))

        environment = os.environ.copy()
        environment["DATABASE_URL_DIRECT"] = TEST_URL
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=ROOT,
            env=environment,
            capture_output=True,
            text=True,
            check=True,
        )
        with engine.begin() as connection:
            user_a = uuid.uuid4()
            user_b = uuid.uuid4()
            connection.execute(
                text(
                    f'GRANT USAGE ON SCHEMA public TO "{role}"; '
                    f'GRANT SELECT, INSERT, UPDATE, DELETE ON patients, visits, predictions TO "{role}";'
                )
            )
            connection.execute(text(f'GRANT SELECT ON model_registry TO "{role}"'))
            connection.execute(
                text(
                    'INSERT INTO neon_auth."user" (id) VALUES (:user_a), (:user_b) ON CONFLICT DO NOTHING'
                ),
                {"user_a": user_a, "user_b": user_b},
            )

        patient_id = uuid.uuid4()
        visit_id = uuid.uuid4()
        prediction_id = uuid.uuid4()
        model_id = uuid.uuid4()
        model_version = f"rls-test-{uuid.uuid4().hex[:12]}"
        sessions = sessionmaker(engine, expire_on_commit=False)
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO model_registry "
                    "(id, model_version, model_name, model_sha256, preprocessing_sha256, "
                    "dataset_fingerprint, metadata, registered_by, registered_at) "
                    "VALUES (:id, :version, 'RLS test model', :hash, :hash, :hash, "
                    "'{}'::jsonb, :registered_by, now())"
                ),
                {
                    "id": model_id,
                    "version": model_version,
                    "hash": "a" * 64,
                    "registered_by": user_a,
                },
            )
        with sessions.begin() as session:
            session.execute(text(f'SET LOCAL ROLE "{role}"'))
            set_request_user(session, str(user_b), is_admin=True)
            session.execute(
                text(
                    "INSERT INTO patients "
                    "(id, owner_user_id, display_label, created_at, updated_at) "
                    "VALUES (:id, :owner, 'Synthetic test B', now(), now())"
                ),
                {"id": patient_id, "owner": user_b},
            )
            session.execute(
                text(
                    "INSERT INTO visits "
                    "(id, patient_id, owner_user_id, visit_number, visit_date, created_at) "
                    "VALUES (:visit_id, :patient_id, :owner, 1, DATE '2025-01-01', now())"
                ),
                {"visit_id": visit_id, "patient_id": patient_id, "owner": user_b},
            )
            session.execute(
                text(
                    "INSERT INTO predictions "
                    "(id, patient_id, owner_user_id, model_registry_id, model_version, "
                    "model_sha256, preprocessing_sha256, predicted_class, probability_ms, "
                    "probability_non_ms, input_snapshot, created_at) "
                    "VALUES (:id, :patient_id, :owner, :model_id, :version, "
                    ":hash, :hash, 'Non_MS', 0.4, 0.6, '{}'::jsonb, now())"
                ),
                {
                    "id": prediction_id,
                    "patient_id": patient_id,
                    "owner": user_b,
                    "model_id": model_id,
                    "version": model_version,
                    "hash": "a" * 64,
                },
            )

        with sessions.begin() as session:
            session.execute(text(f'SET LOCAL ROLE "{role}"'))
            context_user = session.scalar(text("SELECT current_setting('app.user_id', true)"))
            context_admin = session.scalar(text("SELECT current_setting('app.is_admin', true)"))
            assert context_user in (None, "")
            assert context_admin in (None, "")
            set_request_user(session, str(user_a))
            visible = session.scalar(
                text("SELECT count(*) FROM patients WHERE id = :id"), {"id": patient_id}
            )
            visible_visits = session.scalar(
                text("SELECT count(*) FROM visits WHERE patient_id = :id"), {"id": patient_id}
            )
            visible_predictions = session.scalar(
                text("SELECT count(*) FROM predictions WHERE patient_id = :id"),
                {"id": patient_id},
            )
            assert visible == visible_visits == visible_predictions == 0

        with sessions.begin() as session:
            session.execute(text(f'SET LOCAL ROLE "{role}"'))
            set_request_user(session, str(user_b))
            session.execute(text("DELETE FROM patients WHERE id = :id"), {"id": patient_id})

        with pytest.raises(IntegrityError):
            with sessions.begin() as session:
                session.execute(text(f'SET LOCAL ROLE "{role}"'))
                set_request_user(session, str(user_a))
                session.execute(
                    text(
                        "INSERT INTO patients "
                        "(id, owner_user_id, display_label, age_at_baseline_years, created_at, updated_at) "
                        "VALUES (:id, :owner, 'Invalid synthetic age', 121, now(), now())"
                    ),
                    {"id": uuid.uuid4(), "owner": user_a},
                )

        with engine.connect() as connection:
            assert (
                connection.execute(
                    text("SELECT count(*) FROM patients WHERE id = :id"), {"id": patient_id}
                ).scalar_one()
                == 0
            )
            assert (
                connection.execute(
                    text("SELECT count(*) FROM visits WHERE id = :id"), {"id": visit_id}
                ).scalar_one()
                == 0
            )
            assert (
                connection.execute(
                    text("SELECT count(*) FROM predictions WHERE id = :id"), {"id": prediction_id}
                ).scalar_one()
                == 0
            )
        # Exercise HTTP CRUD and saved-model persistence through real PostgreSQL.
        from backend.app.auth import AuthenticatedUser
        from backend.app.db import get_db_session
        from backend.app.dependencies import authenticated_user
        from backend.app.main import app
        from fastapi.testclient import TestClient

        with engine.begin() as connection:
            connection.execute(text(f'GRANT INSERT, UPDATE ON model_registry TO "{role}"'))

        def test_session():
            with sessions.begin() as session:
                session.execute(text(f'SET LOCAL ROLE "{role}"'))
                yield session

        app.dependency_overrides[get_db_session] = test_session
        app.dependency_overrides[authenticated_user] = lambda: AuthenticatedUser(user_a, True)
        try:
            with TestClient(app) as client:
                assert (
                    client.post(
                        "/api/v1/models/register-current", json={"activate": True}
                    ).status_code
                    == 201
                )
                created = client.post(
                    "/api/v1/patients",
                    json={
                        "display_label": "API synthetic",
                        "age_at_baseline_years": 35,
                        "sex": "Female",
                    },
                )
                assert created.status_code == 201
                patient_path = "/api/v1/patients/" + created.json()["id"]
                for number, date, days in [(1, "2025-01-01", 0), (2, "2025-07-01", 181)]:
                    visit = client.post(
                        patient_path + "/visits",
                        json={
                            "visit_number": number,
                            "visit_date": date,
                            "days_from_baseline": days,
                        },
                    )
                    assert visit.status_code == 201
                assert len(client.get(patient_path + "/visits").json()) == 2
                prediction = client.post(patient_path + "/predictions")
                assert prediction.status_code == 201, prediction.text
                saved = prediction.json()
                assert abs(saved["probability_ms"] + saved["probability_non_ms"] - 1) < 1e-6
                assert (
                    client.patch(patient_path, json={"age_at_baseline_years": 40}).status_code
                    == 200
                )
                assert (
                    client.get(patient_path + "/predictions/" + saved["id"]).json()[
                        "input_snapshot"
                    ]
                    == saved["input_snapshot"]
                )
                app.dependency_overrides[authenticated_user] = lambda: AuthenticatedUser(
                    user_b, False
                )
                assert client.get(patient_path).status_code == 404
                assert (
                    client.post(
                        "/api/v1/models/register-current", json={"activate": True}
                    ).status_code
                    == 403
                )
                app.dependency_overrides[authenticated_user] = lambda: AuthenticatedUser(
                    user_a, True
                )
                assert (
                    client.request("DELETE", patient_path, json={"confirm": True}).status_code
                    == 204
                )
        finally:
            app.dependency_overrides.clear()
    finally:
        with engine.begin() as connection:
            connection.execute(text(f'DROP OWNED BY "{role}"'))
            connection.execute(text(f'DROP ROLE IF EXISTS "{role}"'))
        engine.dispose()
