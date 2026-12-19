"""Supabase JWT authentication dependency for FastAPI (Phase 5 - Stage 1).

Verifies incoming HTTP Bearer access tokens issued by Supabase Auth:
- Primary verification via Supabase JWKS endpoint for asymmetric signing keys
  (ES256, RS256, EdDSA).
- Optional legacy HS256 verification only when SUPABASE_JWT_SECRET is explicitly
  configured in backend settings.
- Strictly validates signature, expiration (exp), issuer (iss), audience (aud),
  and non-empty subject (sub).
"""

from dataclasses import dataclass
from functools import lru_cache
import logging
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt

from app.core.config import settings

logger = logging.getLogger(__name__)

ASYMMETRIC_ALGORITHMS = {"ES256", "RS256", "EdDSA"}
bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthenticatedUser:
    """Lightweight representation of the verified Supabase user."""

    id: str
    email: Optional[str] = None
    role: Optional[str] = None


@lru_cache(maxsize=4)
def _get_jwk_client(jwks_url: str) -> jwt.PyJWKClient:
    """Return a cached JWKS client keyed by the Supabase JWKS URL."""
    return jwt.PyJWKClient(
        jwks_url,
        cache_keys=True,
        cache_jwk_set=True,
        lifespan=300,
        timeout=10,
    )


def _unauthorized(detail: str) -> HTTPException:
    """Construct a standard HTTP 401 exception with Bearer challenge header."""
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def verify_supabase_token(token: str) -> AuthenticatedUser:
    """Validate a Supabase JWT access token and return the authenticated user."""
    cleaned_token = token.strip()
    if not cleaned_token:
        raise _unauthorized("Authentication credentials were not provided.")

    if not settings.is_supabase_url_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Supabase authentication is not configured on the server. "
                "Please set SUPABASE_URL in backend/.env."
            ),
        )

    try:
        header = jwt.get_unverified_header(cleaned_token)
    except jwt.PyJWTError as exc:
        raise _unauthorized("Invalid authentication token.") from exc

    alg = header.get("alg")
    decode_options = {"require": ["exp", "sub", "aud", "iss"]}

    try:
        if alg in ASYMMETRIC_ALGORITHMS:
            jwk_client = _get_jwk_client(settings.supabase_jwks_url)
            signing_key = jwk_client.get_signing_key_from_jwt(cleaned_token)
            payload = jwt.decode(
                cleaned_token,
                signing_key.key,
                algorithms=[alg],
                audience=settings.supabase_jwt_audience,
                issuer=settings.supabase_issuer,
                options=decode_options,
                leeway=10,
            )
        elif alg == "HS256":
            if not settings.is_supabase_jwt_secret_configured:
                raise _unauthorized("Invalid authentication token.")
            payload = jwt.decode(
                cleaned_token,
                settings.supabase_jwt_secret.strip(),
                algorithms=["HS256"],
                audience=settings.supabase_jwt_audience,
                issuer=settings.supabase_issuer,
                options=decode_options,
                leeway=10,
            )
        else:
            raise _unauthorized("Invalid authentication token.")
    except HTTPException:
        raise
    except jwt.ExpiredSignatureError as exc:
        raise _unauthorized("Authentication token has expired.") from exc
    except jwt.PyJWKClientConnectionError as exc:
        logger.warning("Failed to connect to Supabase JWKS endpoint.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to verify authentication token right now. Please try again.",
        ) from exc
    except (jwt.PyJWKClientError, jwt.PyJWTError) as exc:
        raise _unauthorized("Invalid authentication token.") from exc

    subject = str(payload.get("sub") or "").strip()
    if not subject:
        raise _unauthorized("Invalid authentication token.")

    email = payload.get("email")
    role = payload.get("role")
    return AuthenticatedUser(
        id=subject,
        email=str(email) if email is not None else None,
        role=str(role) if role is not None else None,
    )


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> AuthenticatedUser:
    """FastAPI dependency requiring a valid Supabase Bearer token."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized("Authentication credentials were not provided.")

    return verify_supabase_token(credentials.credentials)
