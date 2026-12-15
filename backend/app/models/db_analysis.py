"""SQLAlchemy ORM model for persisted resume–job compatibility analyses."""

from datetime import datetime, timezone
import uuid
from sqlalchemy import DateTime, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class AnalysisRecord(Base):
    """Database table storing completed resume compatibility analyses.

    Privacy note: Uploaded PDF binaries and full extracted resume text are
    intentionally NOT stored in this table.
    """

    __tablename__ = "analyses"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    user_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    job_role: Mapped[str] = mapped_column(String(255), nullable=False)
    resume_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    resume_char_count: Mapped[int] = mapped_column(Integer, nullable=False)
    job_description: Mapped[str] = mapped_column(Text, nullable=False)
    job_description_char_count: Mapped[int] = mapped_column(Integer, nullable=False)

    compatibility_score: Mapped[int] = mapped_column(Integer, nullable=False)
    required_matched_count: Mapped[int] = mapped_column(Integer, nullable=False)
    required_total_count: Mapped[int] = mapped_column(Integer, nullable=False)
    required_coverage_percentage: Mapped[int] = mapped_column(Integer, nullable=False)
    required_weight_applied: Mapped[int] = mapped_column(Integer, nullable=False)
    preferred_matched_count: Mapped[int] = mapped_column(Integer, nullable=False)
    preferred_total_count: Mapped[int] = mapped_column(Integer, nullable=False)
    preferred_coverage_percentage: Mapped[int] = mapped_column(Integer, nullable=False)
    preferred_weight_applied: Mapped[int] = mapped_column(Integer, nullable=False)

    matching_skills: Mapped[list] = mapped_column(JSON, nullable=False)
    missing_skills: Mapped[dict] = mapped_column(JSON, nullable=False)
    keyword_analysis: Mapped[dict] = mapped_column(JSON, nullable=False)
    resume_strengths: Mapped[dict] = mapped_column(JSON, nullable=False)
    improvement_recommendations: Mapped[dict] = mapped_column(JSON, nullable=False)

    overall_summary: Mapped[str] = mapped_column(Text, nullable=False)
    top_three_priorities: Mapped[list] = mapped_column(JSON, nullable=False)
    model_used: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
