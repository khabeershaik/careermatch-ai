"""Standalone PostgreSQL connectivity check for CareerMatch AI.

Reads TEST_DATABASE_URL from the current environment, connects using the app's
SQLAlchemy + psycopg2 configuration, executes `SELECT 1`, and reports success
or a sanitized error without printing credentials or modifying any tables.

Usage (from backend/ with .venv active):
    $env:TEST_DATABASE_URL = "postgresql://..."
    python scripts/test_postgres_connection.py
    Remove-Item Env:TEST_DATABASE_URL
"""

import os
from pathlib import Path
import re
import sys

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError

# Ensure `app` package imports resolve when run from backend/ or repo root
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db.database import build_engine, normalize_database_url  # noqa: E402

_CREDENTIALS_IN_URL_RE = re.compile(r"://[^/\s@]+@")


def _sanitize_error(exc: Exception) -> str:
    """Scrub any embedded user:password@ segments from exception text."""
    raw = str(getattr(exc, "orig", None) or exc)
    scrubbed = _CREDENTIALS_IN_URL_RE.sub("://***:***@", raw)
    first_line = scrubbed.strip().splitlines()[0] if scrubbed.strip() else type(exc).__name__
    return f"{type(exc).__name__}: {first_line[:240]}"


def main() -> int:
    raw_url = os.environ.get("TEST_DATABASE_URL", "").strip()
    if not raw_url:
        print(
            "ERROR: TEST_DATABASE_URL is not set in the current environment.\n"
            "Set $env:TEST_DATABASE_URL in PowerShell and try again."
        )
        return 1

    normalized_url = normalize_database_url(raw_url)
    if normalized_url.startswith("sqlite"):
        print(
            "ERROR: TEST_DATABASE_URL points to SQLite. "
            "Provide a PostgreSQL URI (postgresql://...) to test Supabase connectivity."
        )
        return 1

    try:
        parsed = make_url(normalized_url)
    except Exception as exc:
        print(f"ERROR: Invalid TEST_DATABASE_URL format ({_sanitize_error(exc)}).")
        return 1

    if parsed.get_backend_name() != "postgresql":
        print(
            f"ERROR: Unsupported backend '{parsed.get_backend_name()}'. "
            "Expected a PostgreSQL connection string."
        )
        return 1

    host = parsed.host or "unknown-host"
    port = parsed.port or 5432
    database_name = parsed.database or "postgres"
    print(f"Testing PostgreSQL connection to host={host} port={port} db={database_name} ...")

    engine = None
    try:
        engine = build_engine(normalized_url)
        with engine.connect() as connection:
            value = connection.execute(text("SELECT 1")).scalar_one()

        if value == 1:
            print("SUCCESS: Connected to PostgreSQL and verified `SELECT 1` -> 1.")
            return 0

        print(f"ERROR: Unexpected `SELECT 1` result: {value!r}")
        return 1
    except SQLAlchemyError as exc:
        print(f"ERROR: Database connection failed ({_sanitize_error(exc)}).")
        print(
            "Hint: Verify you copied the Supabase Session Pooler URI (port 5432), "
            "replaced the password placeholder, and included ?sslmode=require."
        )
        return 1
    except Exception as exc:
        print(f"ERROR: Unexpected failure ({_sanitize_error(exc)}).")
        return 1
    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
