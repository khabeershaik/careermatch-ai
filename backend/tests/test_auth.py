"""Automated tests for Supabase JWT authentication (Phase 5 - Stage 1)."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric import ec, rsa
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
import jwt

from app.core import auth as auth_module
from app.core.auth import AuthenticatedUser, get_current_user
from app.core.config import settings

TEST_SUPABASE_URL = "https://example-project.supabase.co"
TEST_ISSUER = f"{TEST_SUPABASE_URL}/auth/v1"
TEST_HS256_SECRET = "test-legacy-hs256-secret-with-sufficient-length-32chars"

# Ephemeral FastAPI app to test Depends(get_current_user) without modifying app routes yet
_test_app = FastAPI()


@_test_app.get("/protected")
def _protected_route(user: AuthenticatedUser = Depends(get_current_user)):
    return {"id": user.id, "email": user.email, "role": user.role}


auth_client = TestClient(_test_app)


def _generate_ec_keypair():
    private_key = ec.generate_private_key(ec.SECP256R1())
    return private_key, private_key.public_key()


def _generate_rsa_keypair():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return private_key, private_key.public_key()


def _base_claims(**overrides) -> dict:
    now = datetime.now(timezone.utc)
    claims = {
        "sub": "11111111-2222-3333-4444-555555555555",
        "email": "candidate@example.com",
        "role": "authenticated",
        "aud": "authenticated",
        "iss": TEST_ISSUER,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=15)).timestamp()),
    }
    claims.update(overrides)
    return claims


def test_missing_bearer_token_returns_401():
    response = auth_client.get("/protected")
    assert response.status_code == 401
    assert response.headers.get("www-authenticate") == "Bearer"


def test_malformed_authorization_header_returns_401():
    response = auth_client.get(
        "/protected",
        headers={"Authorization": "Basic dXNlcjpwYXNz"},
    )
    assert response.status_code == 401


def test_garbage_jwt_returns_401(monkeypatch):
    monkeypatch.setattr(settings, "supabase_url", TEST_SUPABASE_URL)
    response = auth_client.get(
        "/protected",
        headers={"Authorization": "Bearer not-a-valid-jwt"},
    )
    assert response.status_code == 401


def test_valid_es256_token_via_jwks(monkeypatch):
    monkeypatch.setattr(settings, "supabase_url", TEST_SUPABASE_URL)
    monkeypatch.setattr(settings, "supabase_jwt_secret", "")

    private_key, public_key = _generate_ec_keypair()
    token = jwt.encode(
        _base_claims(),
        private_key,
        algorithm="ES256",
        headers={"kid": "test-ec-key"},
    )

    mock_jwk_client = SimpleNamespace(
        get_signing_key_from_jwt=lambda _tok: SimpleNamespace(key=public_key)
    )
    with patch.object(auth_module, "_get_jwk_client", return_value=mock_jwk_client):
        response = auth_client.get(
            "/protected",
            headers={"Authorization": f"Bearer {token}"},
        )

    assert response.status_code == 200
    assert response.json() == {
        "id": "11111111-2222-3333-4444-555555555555",
        "email": "candidate@example.com",
        "role": "authenticated",
    }


def test_valid_rs256_token_via_jwks(monkeypatch):
    monkeypatch.setattr(settings, "supabase_url", TEST_SUPABASE_URL)

    private_key, public_key = _generate_rsa_keypair()
    token = jwt.encode(
        _base_claims(sub="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"),
        private_key,
        algorithm="RS256",
        headers={"kid": "test-rsa-key"},
    )

    mock_jwk_client = SimpleNamespace(
        get_signing_key_from_jwt=lambda _tok: SimpleNamespace(key=public_key)
    )
    with patch.object(auth_module, "_get_jwk_client", return_value=mock_jwk_client):
        response = auth_client.get(
            "/protected",
            headers={"Authorization": f"Bearer {token}"},
        )

    assert response.status_code == 200
    assert response.json()["id"] == "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"


def test_legacy_hs256_allowed_only_when_configured(monkeypatch):
    monkeypatch.setattr(settings, "supabase_url", TEST_SUPABASE_URL)
    token = jwt.encode(_base_claims(), TEST_HS256_SECRET, algorithm="HS256")

    # Rejected when SUPABASE_JWT_SECRET is unset
    monkeypatch.setattr(settings, "supabase_jwt_secret", "")
    rejected = auth_client.get(
        "/protected",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert rejected.status_code == 401

    # Accepted when SUPABASE_JWT_SECRET is explicitly configured
    monkeypatch.setattr(settings, "supabase_jwt_secret", TEST_HS256_SECRET)
    accepted = auth_client.get(
        "/protected",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert accepted.status_code == 200
    assert accepted.json()["id"] == "11111111-2222-3333-4444-555555555555"


def test_expired_token_returns_401(monkeypatch):
    monkeypatch.setattr(settings, "supabase_url", TEST_SUPABASE_URL)
    private_key, public_key = _generate_ec_keypair()
    expired_time = int((datetime.now(timezone.utc) - timedelta(minutes=5)).timestamp())
    token = jwt.encode(
        _base_claims(exp=expired_time),
        private_key,
        algorithm="ES256",
        headers={"kid": "test-ec-key"},
    )

    mock_jwk_client = SimpleNamespace(
        get_signing_key_from_jwt=lambda _tok: SimpleNamespace(key=public_key)
    )
    with patch.object(auth_module, "_get_jwk_client", return_value=mock_jwk_client):
        response = auth_client.get(
            "/protected",
            headers={"Authorization": f"Bearer {token}"},
        )

    assert response.status_code == 401
    assert "expired" in response.json()["detail"].lower()


def test_jwt_clock_skew_leeway_tolerance(monkeypatch):
    monkeypatch.setattr(settings, "supabase_url", TEST_SUPABASE_URL)
    monkeypatch.setattr(settings, "supabase_jwt_secret", TEST_HS256_SECRET)

    now = datetime.now(timezone.utc)
    within_leeway_exp = int((now - timedelta(seconds=5)).timestamp())
    beyond_leeway_exp = int((now - timedelta(seconds=15)).timestamp())

    private_key, public_key = _generate_ec_keypair()
    es256_within = jwt.encode(
        _base_claims(exp=within_leeway_exp),
        private_key,
        algorithm="ES256",
        headers={"kid": "test-ec-key"},
    )
    es256_beyond = jwt.encode(
        _base_claims(exp=beyond_leeway_exp),
        private_key,
        algorithm="ES256",
        headers={"kid": "test-ec-key"},
    )

    mock_jwk_client = SimpleNamespace(
        get_signing_key_from_jwt=lambda _tok: SimpleNamespace(key=public_key)
    )
    with patch.object(auth_module, "_get_jwk_client", return_value=mock_jwk_client):
        assert (
            auth_client.get(
                "/protected",
                headers={"Authorization": f"Bearer {es256_within}"},
            ).status_code
            == 200
        )
        expired_resp = auth_client.get(
            "/protected",
            headers={"Authorization": f"Bearer {es256_beyond}"},
        )
        assert expired_resp.status_code == 401
        assert "expired" in expired_resp.json()["detail"].lower()

    hs256_within = jwt.encode(
        _base_claims(exp=within_leeway_exp),
        TEST_HS256_SECRET,
        algorithm="HS256",
    )
    hs256_beyond = jwt.encode(
        _base_claims(exp=beyond_leeway_exp),
        TEST_HS256_SECRET,
        algorithm="HS256",
    )
    assert (
        auth_client.get(
            "/protected",
            headers={"Authorization": f"Bearer {hs256_within}"},
        ).status_code
        == 200
    )
    hs256_expired_resp = auth_client.get(
        "/protected",
        headers={"Authorization": f"Bearer {hs256_beyond}"},
    )
    assert hs256_expired_resp.status_code == 401
    assert "expired" in hs256_expired_resp.json()["detail"].lower()


def test_invalid_signature_returns_401(monkeypatch):
    monkeypatch.setattr(settings, "supabase_url", TEST_SUPABASE_URL)
    signer_private, _ = _generate_ec_keypair()
    _, other_public = _generate_ec_keypair()

    token = jwt.encode(
        _base_claims(),
        signer_private,
        algorithm="ES256",
        headers={"kid": "test-ec-key"},
    )

    mock_jwk_client = SimpleNamespace(
        get_signing_key_from_jwt=lambda _tok: SimpleNamespace(key=other_public)
    )
    with patch.object(auth_module, "_get_jwk_client", return_value=mock_jwk_client):
        response = auth_client.get(
            "/protected",
            headers={"Authorization": f"Bearer {token}"},
        )

    assert response.status_code == 401


def test_wrong_issuer_or_audience_returns_401(monkeypatch):
    monkeypatch.setattr(settings, "supabase_url", TEST_SUPABASE_URL)
    private_key, public_key = _generate_ec_keypair()
    mock_jwk_client = SimpleNamespace(
        get_signing_key_from_jwt=lambda _tok: SimpleNamespace(key=public_key)
    )

    wrong_iss_token = jwt.encode(
        _base_claims(iss="https://evil.supabase.co/auth/v1"),
        private_key,
        algorithm="ES256",
    )
    wrong_aud_token = jwt.encode(
        _base_claims(aud="wrong-audience"),
        private_key,
        algorithm="ES256",
    )
    missing_sub_token = jwt.encode(
        _base_claims(sub=""),
        private_key,
        algorithm="ES256",
    )

    with patch.object(auth_module, "_get_jwk_client", return_value=mock_jwk_client):
        assert (
            auth_client.get(
                "/protected",
                headers={"Authorization": f"Bearer {wrong_iss_token}"},
            ).status_code
            == 401
        )
        assert (
            auth_client.get(
                "/protected",
                headers={"Authorization": f"Bearer {wrong_aud_token}"},
            ).status_code
            == 401
        )
        assert (
            auth_client.get(
                "/protected",
                headers={"Authorization": f"Bearer {missing_sub_token}"},
            ).status_code
            == 401
        )


def test_missing_supabase_url_returns_503(monkeypatch):
    monkeypatch.setattr(settings, "supabase_url", "")
    private_key, _ = _generate_ec_keypair()
    token = jwt.encode(_base_claims(), private_key, algorithm="ES256")

    response = auth_client.get(
        "/protected",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 503


def test_unsupported_algorithm_returns_401(monkeypatch):
    monkeypatch.setattr(settings, "supabase_url", TEST_SUPABASE_URL)
    unsigned_token = jwt.encode(_base_claims(), key=None, algorithm="none")

    response = auth_client.get(
        "/protected",
        headers={"Authorization": f"Bearer {unsigned_token}"},
    )
    assert response.status_code == 401
