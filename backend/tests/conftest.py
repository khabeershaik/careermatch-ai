"""Pytest fixtures providing an isolated temporary SQLite database per test."""

import pytest
from sqlalchemy.orm import sessionmaker

from app.db import database as db_module
from app.db.database import Base, build_engine
from app.main import app


@pytest.fixture(autouse=True)
def isolated_test_db(tmp_path, monkeypatch):
    """Use a fresh temporary SQLite file for every test so local dev DB stays untouched."""
    db_file = tmp_path / "test_careermatch.db"
    test_url = f"sqlite:///{db_file.as_posix()}"
    test_engine = build_engine(test_url)
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=test_engine
    )

    monkeypatch.setattr(db_module, "engine", test_engine)
    monkeypatch.setattr(db_module, "SessionLocal", TestingSessionLocal)

    from app.models.db_analysis import AnalysisRecord  # noqa: F401

    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[db_module.get_db] = override_get_db
    try:
        yield db_file
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()
