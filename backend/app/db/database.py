"""SQLAlchemy database setup supporting SQLite (dev) and PostgreSQL/Supabase (prod)."""

from collections.abc import Generator
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import BACKEND_DIR, settings


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def normalize_database_url(raw_url: str) -> str:
    """Normalize DATABASE_URL for SQLAlchemy 2.0 across SQLite and PostgreSQL/Supabase."""
    url = raw_url.strip()
    if url.startswith("postgres://"):
        # SQLAlchemy 2.0 requires the 'postgresql://' scheme
        url = "postgresql://" + url[len("postgres://") :]

    # Anchor relative SQLite paths (e.g. sqlite:///./careermatch.db) inside backend/
    if url.startswith("sqlite:///./"):
        relative_part = url[len("sqlite:///./") :]
        resolved_path = (BACKEND_DIR / relative_part).resolve()
        return f"sqlite:///{resolved_path.as_posix()}"

    return url


def build_engine(database_url: str) -> Engine:
    """Create a SQLAlchemy engine with dialect-appropriate connection options."""
    normalized_url = normalize_database_url(database_url)
    if normalized_url.startswith("sqlite"):
        return create_engine(
            normalized_url,
            connect_args={"check_same_thread": False},
        )
    return create_engine(
        normalized_url,
        pool_pre_ping=True,
    )


engine = build_engine(settings.database_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db() -> None:
    """Create database tables if they do not already exist."""
    # Import ORM models so SQLAlchemy registers metadata before create_all
    from app.models.db_analysis import AnalysisRecord  # noqa: F401

    Base.metadata.create_all(bind=engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a database session and closes it safely."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
