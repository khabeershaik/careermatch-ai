"""Automated tests for Phase 4 SQLAlchemy persistence and history endpoints."""

import time
from unittest.mock import patch
from fastapi.testclient import TestClient
from sqlalchemy import inspect
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.db import database as db_module
from app.db.database import build_engine, normalize_database_url
from app.main import app
from app.models.db_analysis import AnalysisRecord
from tests.test_api import VALID_JD, make_mock_gemini_output, make_pdf_bytes

client = TestClient(app)


def test_database_table_created(isolated_test_db):
    test_engine = build_engine(f"sqlite:///{isolated_test_db.as_posix()}")
    inspector = inspect(test_engine)
    assert "analyses" in inspector.get_table_names()
    columns = {col["name"] for col in inspector.get_columns("analyses")}
    assert "resume_text" not in columns
    assert "resume_pdf" not in columns
    assert {"id", "job_role", "resume_filename", "compatibility_score", "created_at"}.issubset(
        columns
    )
    test_engine.dispose()


def test_postgres_url_normalization():
    assert (
        normalize_database_url("postgres://user:pass@db.example.com:5432/postgres")
        == "postgresql://user:pass@db.example.com:5432/postgres"
    )


def test_analyze_persists_and_history_crud(monkeypatch, isolated_test_db):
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
            files={"resume": ("first_resume.pdf", pdf_bytes, "application/pdf")},
            data={"job_description": VALID_JD, "job_role": "Backend Engineer"},
        )
        assert first_resp.status_code == 200
        first_data = first_resp.json()

        # Ensure slight timestamp ordering difference
        time.sleep(0.02)

        second_resp = client.post(
            "/api/analyze",
            files={"resume": ("second_resume.pdf", pdf_bytes, "application/pdf")},
            data={"job_description": VALID_JD, "job_role": "Full-Stack Developer"},
        )
        assert second_resp.status_code == 200
        second_data = second_resp.json()

    # Verify resume text was not saved in DB
    db_gen = app.dependency_overrides[db_module.get_db]()
    db = next(db_gen)
    try:
        stored = db.get(AnalysisRecord, first_data["id"])
        assert stored is not None
        assert secret_resume_phrase not in str(stored.__dict__)
    finally:
        db.close()

    # List history newest first
    list_resp = client.get("/api/history")
    assert list_resp.status_code == 200
    history = list_resp.json()
    assert history["total"] == 2
    assert history["items"][0]["id"] == second_data["id"]
    assert history["items"][0]["job_role"] == "Full-Stack Developer"
    assert history["items"][1]["id"] == first_data["id"]

    # Retrieve single report detail
    detail_resp = client.get(f"/api/history/{first_data['id']}")
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert detail["id"] == first_data["id"]
    assert detail["job_role"] == "Backend Engineer"
    assert detail["compatibility"]["score"] == 62
    assert detail["job_description"] == VALID_JD

    # Delete single report
    delete_resp = client.delete(f"/api/history/{first_data['id']}")
    assert delete_resp.status_code == 200
    assert delete_resp.json()["id"] == first_data["id"]

    # Verify deleted record returns 404
    missing_resp = client.get(f"/api/history/{first_data['id']}")
    assert missing_resp.status_code == 404

    delete_missing_resp = client.delete(f"/api/history/{first_data['id']}")
    assert delete_missing_resp.status_code == 404


def test_persistence_across_app_restart(monkeypatch, isolated_test_db):
    monkeypatch.setattr(settings, "gemini_api_key", "fake-test-key-for-mock")
    mock_output = make_mock_gemini_output()
    pdf_bytes = make_pdf_bytes("Jane Doe - Python, FastAPI, React")

    with patch(
        "app.services.gemini_service._call_gemini_sync",
        return_value=mock_output,
    ):
        save_resp = client.post(
            "/api/analyze",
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
            list_resp = restarted_client.get("/api/history")
            assert list_resp.status_code == 200
            items = list_resp.json()["items"]
            assert len(items) == 1
            assert items[0]["id"] == saved_id
            assert items[0]["job_role"] == "Platform Engineer"

            detail_resp = restarted_client.get(f"/api/history/{saved_id}")
            assert detail_resp.status_code == 200
            assert detail_resp.json()["resume_filename"] == "restart_test.pdf"
    finally:
        restarted_engine.dispose()
