"""Pytest fixtures providing isolated SQLite DB and real ES256 Supabase JWT headers."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric import ec
import jwt
import pytest
from sqlalchemy.orm import sessionmaker

from app.core import auth as auth_module
from app.core.config import settings
from app.db import database as db_module
from app.db.database import Base, build_engine
from app.main import app

TEST_SUPABASE_URL = "https://example-project.supabase.co"
USER_A_ID = "11111111-1111-1111-1111-111111111111"
USER_B_ID = "22222222-2222-2222-2222-222222222222"

_TEST_EC_PRIVATE_KEY = ec.generate_private_key(ec.SECP256R1())
_TEST_EC_PUBLIC_KEY = _TEST_EC_PRIVATE_KEY.public_key()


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


@pytest.fixture()
def make_auth_headers(monkeypatch):
    """Configure test JWKS verification and return a factory for signed Bearer headers."""
    monkeypatch.setattr(settings, "supabase_url", TEST_SUPABASE_URL)
    monkeypatch.setattr(settings, "supabase_jwt_secret", "")

    mock_jwk_client = SimpleNamespace(
        get_signing_key_from_jwt=lambda _tok: SimpleNamespace(key=_TEST_EC_PUBLIC_KEY)
    )

    with patch.object(auth_module, "_get_jwk_client", return_value=mock_jwk_client):
        def _build(user_id: str = USER_A_ID, email: str = "user@example.com") -> dict[str, str]:
            now = datetime.now(timezone.utc)
            token = jwt.encode(
                {
                    "sub": user_id,
                    "email": email,
                    "role": "authenticated",
                    "aud": "authenticated",
                    "iss": f"{TEST_SUPABASE_URL}/auth/v1",
                    "iat": int(now.timestamp()),
                    "exp": int((now + timedelta(minutes=15)).timestamp()),
                },
                _TEST_EC_PRIVATE_KEY,
                algorithm="ES256",
                headers={"kid": "test-ec-key"},
            )
            return {"Authorization": f"Bearer {token}"}

        yield _build


@pytest.fixture()
def user_a_headers(make_auth_headers) -> dict[str, str]:
    """Signed Bearer headers for User A."""
    return make_auth_headers(user_id=USER_A_ID, email="usera@example.com")


@pytest.fixture()
def user_b_headers(make_auth_headers) -> dict[str, str]:
    """Signed Bearer headers for User B."""
    return make_auth_headers(user_id=USER_B_ID, email="userb@example.com")
