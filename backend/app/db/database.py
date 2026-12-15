"""SQLAlchemy database setup supporting SQLite (dev) and PostgreSQL/Supabase (prod)."""

from collections.abc import Generator
import logging
from typing import Optional
from urllib.parse import parse_qs, urlparse
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import BACKEND_DIR, settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def normalize_database_url(raw_url: str) -> str:
    """Normalize and validate DATABASE_URL without echoing credentials in errors."""
    url = (raw_url or "").strip()
    if not url:
        raise ValueError("DATABASE_URL cannot be empty.")

    if url.startswith("postgres://"):
        # SQLAlchemy 2.0 requires the 'postgresql://' scheme
        url = "postgresql://" + url[len("postgres://") :]

    # Anchor relative SQLite paths (e.g. sqlite:///./careermatch.db) inside backend/
    if url.startswith("sqlite:///./"):
        relative_part = url[len("sqlite:///./") :]
        resolved_path = (BACKEND_DIR / relative_part).resolve()
        return f"sqlite:///{resolved_path.as_posix()}"

    parsed = urlparse(url)
    scheme = parsed.scheme.lower().split("+", 1)[0]
    if scheme not in {"sqlite", "postgresql"}:
        raise ValueError("DATABASE_URL must use a sqlite or postgresql scheme.")

    if scheme == "postgresql" and not parsed.hostname:
        raise ValueError("PostgreSQL DATABASE_URL is missing a valid database host.")

    return url


def build_engine(
    database_url: str,
    *,
    pool_size: Optional[int] = None,
    max_overflow: Optional[int] = None,
) -> Engine:
    """Create a SQLAlchemy engine with dialect-appropriate SSL and pooling options."""
    normalized_url = normalize_database_url(database_url)
    if normalized_url.startswith("sqlite"):
        return create_engine(
            normalized_url,
            connect_args={"check_same_thread": False},
        )

    effective_pool_size = settings.db_pool_size if pool_size is None else pool_size
    effective_max_overflow = (
        settings.db_max_overflow if max_overflow is None else max_overflow
    )
    if effective_pool_size < 1:
        raise ValueError("DB_POOL_SIZE must be at least 1.")
    if effective_max_overflow < 0:
        raise ValueError("DB_MAX_OVERFLOW cannot be negative.")

    parsed = urlparse(normalized_url)
    query_params = {key.lower(): val for key, val in parse_qs(parsed.query).items()}
    connect_args: dict[str, str] = {}
    if "sslmode" not in query_params:
        # Supabase PostgreSQL requires SSL for external connections
        connect_args["sslmode"] = "require"

    return create_engine(
        normalized_url,
        connect_args=connect_args,
        pool_pre_ping=True,
        pool_recycle=300,
        pool_size=effective_pool_size,
        max_overflow=effective_max_overflow,
    )


engine = build_engine(settings.database_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db() -> None:
    """Create database tables on startup when AUTO_INIT_DB is enabled."""
    if not settings.auto_init_db:
        logger.info("Skipping automatic schema creation (AUTO_INIT_DB=false).")
        return

    # Import ORM models so SQLAlchemy registers metadata before create_all
    from app.models.db_analysis import AnalysisRecord  # noqa: F401

    try:
        Base.metadata.create_all(bind=engine)
    except Exception as exc:
        logger.error("Database initialization failed (%s).", type(exc).__name__)
        raise RuntimeError(
            "Failed to initialize the configured database. Check database connectivity and schema."
        ) from exc


def check_database_readiness(db: Session) -> str:
    """Run SELECT 1 against the active database session and return dialect name."""
    db.execute(text("SELECT 1"))
    return db.get_bind().dialect.name


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a database session and closes it safely."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
