"""Automated tests for database persistence, auth protection, and multi-user isolation."""

import time
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from sqlalchemy import inspect
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import sessionmaker
from sqlalchemy.schema import CreateTable

from app.core.config import settings
from app.db import database as db_module
from app.db.database import build_engine, normalize_database_url
from app.main import app
from app.models.db_analysis import AnalysisRecord
from tests.conftest import USER_A_ID, USER_B_ID
from tests.test_api import VALID_JD, make_mock_gemini_output, make_pdf_bytes

client = TestClient(app)


def test_database_table_created_with_user_id(isolated_test_db):
    test_engine = build_engine(f"sqlite:///{isolated_test_db.as_posix()}")
    inspector = inspect(test_engine)
    assert "analyses" in inspector.get_table_names()

    columns = {col["name"]: col for col in inspector.get_columns("analyses")}
    assert "resume_text" not in columns
    assert "resume_pdf" not in columns
    assert "user_id" in columns
    assert columns["user_id"]["nullable"] is False
    assert {"id", "user_id", "job_role", "resume_filename", "compatibility_score", "created_at"}.issubset(
        columns.keys()
    )
    test_engine.dispose()


def test_postgres_url_normalization():
    assert (
        normalize_database_url("postgres://user:pass@db.example.com:5432/postgres")
        == "postgresql://user:pass@db.example.com:5432/postgres"
    )


def test_postgresql_engine_ssl_and_pool_settings():
    pooler_url = "postgres://postgres.proj:pw@aws-0-us-east-1.pooler.supabase.com:5432/postgres"

    with patch("app.db.database.create_engine", wraps=db_module.create_engine) as spy:
        engine_default_ssl = build_engine(pooler_url)
        try:
            _, kwargs = spy.call_args
            assert kwargs["connect_args"] == {"sslmode": "require"}
            assert kwargs["pool_pre_ping"] is True
            assert kwargs["pool_recycle"] == 300
            assert kwargs["pool_size"] == 5
            assert kwargs["max_overflow"] == 5
            assert engine_default_ssl.dialect.name == "postgresql"
            assert engine_default_ssl.pool.size() == 5
            assert engine_default_ssl.pool._max_overflow == 5
            assert engine_default_ssl.pool._recycle == 300
        finally:
            engine_default_ssl.dispose()

        explicit_ssl_url = f"{pooler_url}?sslmode=verify-full"
        engine_explicit_ssl = build_engine(explicit_ssl_url)
        try:
            _, kwargs_explicit = spy.call_args
            assert kwargs_explicit["connect_args"] == {}
        finally:
            engine_explicit_ssl.dispose()


def test_postgresql_ddl_and_supabase_sql_alignment():
    ddl = str(CreateTable(AnalysisRecord.__table__).compile(dialect=postgresql.dialect()))
    assert "CREATE TABLE analyses" in ddl
    assert "user_id VARCHAR(36) NOT NULL" in ddl
    assert "matching_skills JSON NOT NULL" in ddl
    assert "created_at TIMESTAMP WITH TIME ZONE NOT NULL" in ddl
    assert "resume_text" not in ddl
    assert "resume_pdf" not in ddl

    sql_path = Path(__file__).resolve().parents[2] / "docs" / "supabase_schema.sql"
    sql_text = sql_path.read_text(encoding="utf-8")
    assert "CREATE TABLE IF NOT EXISTS public.analyses" in sql_text
    assert "ix_analyses_user_id" in sql_text
    assert "ix_analyses_created_at" in sql_text
    assert "ALTER TABLE public.analyses ENABLE ROW LEVEL SECURITY;" in sql_text
    assert "CREATE POLICY" not in sql_text.upper()


def test_unauthenticated_requests_return_401():
    pdf_bytes = make_pdf_bytes()

    assert (
        client.post(
            "/api/analyze/preview",
            files={"resume": ("resume.pdf", pdf_bytes, "application/pdf")},
            data={"job_description": VALID_JD},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/analyze",
            files={"resume": ("resume.pdf", pdf_bytes, "application/pdf")},
            data={"job_description": VALID_JD},
        ).status_code
        == 401
    )
    assert client.get("/api/history").status_code == 401
    assert client.get("/api/history/some-id").status_code == 401
    assert client.delete("/api/history/some-id").status_code == 401
    assert client.get("/api/health").status_code == 200


def test_analyze_persists_and_history_crud(monkeypatch, isolated_test_db, user_a_headers):
    monkeypatch.setattr(settings, "gemini_api_key", "fake-test-key-for-mock")
    mock_output = make_mock_gemini_output()
    secret_resume_phrase = "UNIQUE_RESUME_TEXT_SHOULD_NOT_BE_STORED"
    pdf_bytes = make_pdf_bytes(f"Jane Doe\n{secret_resume_phrase}\nPython FastAPI React")

    with patch(
        "app.services.gemini_service._call_gemini_sync",
        return_value=mock_output,
    ):
        first_resp = client.post(
            "/api/analyze",
            headers=user_a_headers,
            files={"resume": ("first_resume.pdf", pdf_bytes, "application/pdf")},
            data={"job_description": VALID_JD, "job_role": "Backend Engineer"},
        )
        assert first_resp.status_code == 200
        first_data = first_resp.json()

        time.sleep(0.02)

        # Sneaky client-supplied user_id must be ignored; owner comes from verified JWT
        second_resp = client.post(
            "/api/analyze",
            headers=user_a_headers,
            files={"resume": ("second_resume.pdf", pdf_bytes, "application/pdf")},
            data={
                "job_description": VALID_JD,
                "job_role": "Full-Stack Developer",
                "user_id": USER_B_ID,
            },
        )
        assert second_resp.status_code == 200
        second_data = second_resp.json()

    # Verify owner is User A and resume text was not saved in DB
    db_gen = app.dependency_overrides[db_module.get_db]()
    db = next(db_gen)
    try:
        stored_first = db.get(AnalysisRecord, first_data["id"])
        stored_second = db.get(AnalysisRecord, second_data["id"])
        assert stored_first is not None and stored_first.user_id == USER_A_ID
        assert stored_second is not None and stored_second.user_id == USER_A_ID
        assert secret_resume_phrase not in str(stored_first.__dict__)
    finally:
        db.close()

    # List history newest first
    list_resp = client.get("/api/history", headers=user_a_headers)
    assert list_resp.status_code == 200
    history = list_resp.json()
    assert history["total"] == 2
    assert history["items"][0]["id"] == second_data["id"]
    assert history["items"][0]["job_role"] == "Full-Stack Developer"
    assert history["items"][1]["id"] == first_data["id"]

    # Retrieve single report detail
    detail_resp = client.get(f"/api/history/{first_data['id']}", headers=user_a_headers)
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert detail["id"] == first_data["id"]
    assert detail["job_role"] == "Backend Engineer"
    assert detail["compatibility"]["score"] == first_data["compatibility"]["score"] == 35
    assert detail["job_description"] == VALID_JD

    # Delete single report
    delete_resp = client.delete(f"/api/history/{first_data['id']}", headers=user_a_headers)
    assert delete_resp.status_code == 200
    assert delete_resp.json()["id"] == first_data["id"]

    # Verify deleted record returns 404
    assert client.get(f"/api/history/{first_data['id']}", headers=user_a_headers).status_code == 404
    assert client.delete(f"/api/history/{first_data['id']}", headers=user_a_headers).status_code == 404


def test_multi_user_isolation(monkeypatch, user_a_headers, user_b_headers):
    monkeypatch.setattr(settings, "gemini_api_key", "fake-test-key-for-mock")
    mock_output = make_mock_gemini_output()
    pdf_bytes = make_pdf_bytes("Jane Doe - Python, FastAPI, React")

    with patch(
        "app.services.gemini_service._call_gemini_sync",
        return_value=mock_output,
    ):
        a_resp = client.post(
            "/api/analyze",
            headers=user_a_headers,
            files={"resume": ("user_a.pdf", pdf_bytes, "application/pdf")},
            data={"job_description": VALID_JD, "job_role": "User A Role"},
        )
        b_resp = client.post(
            "/api/analyze",
            headers=user_b_headers,
            files={"resume": ("user_b.pdf", pdf_bytes, "application/pdf")},
            data={"job_description": VALID_JD, "job_role": "User B Role"},
        )

    assert a_resp.status_code == 200
    assert b_resp.status_code == 200
    a_id = a_resp.json()["id"]
    b_id = b_resp.json()["id"]

    # Each user sees only their own history
    a_history = client.get("/api/history", headers=user_a_headers).json()
    b_history = client.get("/api/history", headers=user_b_headers).json()
    assert [item["id"] for item in a_history["items"]] == [a_id]
    assert [item["id"] for item in b_history["items"]] == [b_id]

    # User A can view their own analysis
    assert client.get(f"/api/history/{a_id}", headers=user_a_headers).status_code == 200

    # User B cannot view or delete User A's analysis (returns 404 without leaking existence)
    assert client.get(f"/api/history/{a_id}", headers=user_b_headers).status_code == 404
    assert client.delete(f"/api/history/{a_id}", headers=user_b_headers).status_code == 404

    # User A's record remains intact after User B's unauthorized delete attempt
    assert client.get(f"/api/history/{a_id}", headers=user_a_headers).status_code == 200


def test_persistence_across_app_restart(monkeypatch, isolated_test_db, user_a_headers):
    monkeypatch.setattr(settings, "gemini_api_key", "fake-test-key-for-mock")
    mock_output = make_mock_gemini_output()
    pdf_bytes = make_pdf_bytes("Jane Doe - Python, FastAPI, React")

    with patch(
        "app.services.gemini_service._call_gemini_sync",
        return_value=mock_output,
    ):
        save_resp = client.post(
            "/api/analyze",
            headers=user_a_headers,
            files={"resume": ("restart_test.pdf", pdf_bytes, "application/pdf")},
            data={"job_description": VALID_JD, "job_role": "Platform Engineer"},
        )
    assert save_resp.status_code == 200
    saved_id = save_resp.json()["id"]

    # Simulate application restart: create a brand-new engine & sessionmaker on the same DB file
    restarted_engine = build_engine(f"sqlite:///{isolated_test_db.as_posix()}")
    RestartedSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=restarted_engine
    )
    monkeypatch.setattr(db_module, "engine", restarted_engine)
    monkeypatch.setattr(db_module, "SessionLocal", RestartedSessionLocal)

    def restarted_get_db():
        db = RestartedSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[db_module.get_db] = restarted_get_db

    try:
        with TestClient(app) as restarted_client:
            list_resp = restarted_client.get("/api/history", headers=user_a_headers)
            assert list_resp.status_code == 200
            items = list_resp.json()["items"]
            assert len(items) == 1
            assert items[0]["id"] == saved_id
            assert items[0]["job_role"] == "Platform Engineer"

            detail_resp = restarted_client.get(
                f"/api/history/{saved_id}", headers=user_a_headers
            )
            assert detail_resp.status_code == 200
            assert detail_resp.json()["resume_filename"] == "restart_test.pdf"
    finally:
        restarted_engine.dispose()
