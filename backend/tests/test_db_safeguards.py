"""Automated tests for database safeguards, AUTO_INIT_DB, pool config, and /api/health/db."""

from unittest.mock import patch
from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import OperationalError

from app.core.config import Settings, settings
from app.db import database as db_module
from app.db.database import build_engine, init_db, normalize_database_url
from app.main import app

client = TestClient(app)


def test_auto_init_db_enabled_creates_tables(tmp_path, monkeypatch):
    fresh_db = tmp_path / "auto_init_true.db"
    fresh_engine = build_engine(f"sqlite:///{fresh_db.as_posix()}")
    monkeypatch.setattr(db_module, "engine", fresh_engine)
    monkeypatch.setattr(settings, "auto_init_db", True)

    try:
        assert inspect(fresh_engine).get_table_names() == []
        init_db()
        assert "analyses" in inspect(fresh_engine).get_table_names()
    finally:
        fresh_engine.dispose()


def test_auto_init_db_disabled_skips_create_all(tmp_path, monkeypatch):
    fresh_db = tmp_path / "auto_init_false.db"
    fresh_engine = build_engine(f"sqlite:///{fresh_db.as_posix()}")
    monkeypatch.setattr(db_module, "engine", fresh_engine)
    monkeypatch.setattr(settings, "auto_init_db", False)

    try:
        init_db()
        assert inspect(fresh_engine).get_table_names() == []

        # Also verify FastAPI lifespan startup respects AUTO_INIT_DB=false
        with TestClient(app) as startup_client:
            health_resp = startup_client.get("/api/health")
            assert health_resp.status_code == 200
        assert inspect(fresh_engine).get_table_names() == []
    finally:
        fresh_engine.dispose()


def test_configurable_pool_settings(monkeypatch):
    monkeypatch.setattr(settings, "db_pool_size", 3)
    monkeypatch.setattr(settings, "db_max_overflow", 2)

    pooler_url = "postgresql://postgres.proj:pw@aws-0-us-east-1.pooler.supabase.com:5432/postgres"
    engine = build_engine(pooler_url)
    try:
        assert engine.pool.size() == 3
        assert engine.pool._max_overflow == 2
        assert engine.pool._recycle == 300
    finally:
        engine.dispose()


def test_invalid_database_config_raises_sanitized_errors():
    secret_invalid_url = "mysql://user:verysecretpassword@db.example.com:3306/app"

    with pytest.raises(ValueError, match="cannot be empty"):
        normalize_database_url("   ")

    with pytest.raises(ValueError, match="sqlite or postgresql") as exc_info:
        normalize_database_url(secret_invalid_url)
    assert "verysecretpassword" not in str(exc_info.value)

    with pytest.raises(ValidationError):
        Settings(database_url="   ", _env_file=None)

    with pytest.raises(ValidationError):
        Settings(db_pool_size=0, _env_file=None)

    with pytest.raises(ValidationError):
        Settings(db_max_overflow=-1, _env_file=None)


def test_database_readiness_success():
    response = client.get("/api/health/db")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ready"
    assert data["database_connected"] is True
    assert data["dialect"] == "sqlite"
    assert isinstance(data["auto_init_db"], bool)
    assert "sqlite:///" not in response.text


def test_database_readiness_failure_returns_sanitized_503():
    leaked_secret = "super-secret-db-password-123"
    db_error = OperationalError(
        "SELECT 1",
        {},
        Exception(f"could not connect to postgresql://postgres:{leaked_secret}@db.internal:5432/postgres"),
    )

    with patch("app.api.routes.check_database_readiness", side_effect=db_error):
        response = client.get("/api/health/db")

    assert response.status_code == 503
    assert response.json() == {"detail": "Database is currently unavailable."}
    assert leaked_secret not in response.text
    assert "postgresql://" not in response.text
