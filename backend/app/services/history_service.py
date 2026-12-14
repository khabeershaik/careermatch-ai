"""Database service functions for persisting and querying analysis history."""

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.analysis import (
    CompatibilityScore,
    GeminiAnalysisOutput,
    HistoryDetailResponse,
    HistoryItemSummary,
    ImprovementRecommendations,
    KeywordAnalysis,
    MissingSkills,
    ResumeStrengths,
    SkillMatch,
)
from app.models.db_analysis import AnalysisRecord


def save_analysis(
    db: Session,
    *,
    job_role: str,
    resume_filename: str,
    resume_char_count: int,
    job_description: str,
    job_description_char_count: int,
    model_used: str,
    compatibility: CompatibilityScore,
    normalized: GeminiAnalysisOutput,
) -> AnalysisRecord:
    """Persist a completed analysis without storing uploaded PDFs or resume text."""
    record = AnalysisRecord(
        job_role=job_role,
        resume_filename=resume_filename,
        resume_char_count=resume_char_count,
        job_description=job_description,
        job_description_char_count=job_description_char_count,
        compatibility_score=compatibility.score,
        required_matched_count=compatibility.required_matched_count,
        required_total_count=compatibility.required_total_count,
        required_coverage_percentage=compatibility.required_coverage_percentage,
        required_weight_applied=compatibility.required_weight_applied,
        preferred_matched_count=compatibility.preferred_matched_count,
        preferred_total_count=compatibility.preferred_total_count,
        preferred_coverage_percentage=compatibility.preferred_coverage_percentage,
        preferred_weight_applied=compatibility.preferred_weight_applied,
        matching_skills=[item.model_dump() for item in normalized.matching_skills],
        missing_skills={
            "required": normalized.required_skills_missing,
            "preferred": normalized.preferred_skills_missing,
        },
        keyword_analysis=normalized.keyword_analysis.model_dump(),
        resume_strengths=normalized.resume_strengths.model_dump(),
        improvement_recommendations=normalized.improvement_recommendations.model_dump(),
        overall_summary=normalized.overall_summary,
        top_three_priorities=normalized.top_three_priorities,
        model_used=model_used,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def list_analyses(db: Session) -> list[HistoryItemSummary]:
    """Retrieve all saved analyses ordered newest first."""
    stmt = select(AnalysisRecord).order_by(desc(AnalysisRecord.created_at))
    records = db.scalars(stmt).all()
    return [
        HistoryItemSummary(
            id=record.id,
            job_role=record.job_role,
            resume_filename=record.resume_filename,
            compatibility_score=record.compatibility_score,
            required_matched_count=record.required_matched_count,
            required_total_count=record.required_total_count,
            preferred_matched_count=record.preferred_matched_count,
            preferred_total_count=record.preferred_total_count,
            model_used=record.model_used,
            created_at=record.created_at,
        )
        for record in records
    ]


def get_analysis_detail(db: Session, analysis_id: str) -> HistoryDetailResponse | None:
    """Retrieve one full saved analysis record by ID, or None if missing."""
    record = db.get(AnalysisRecord, analysis_id)
    if record is None:
        return None

    compatibility = CompatibilityScore(
        score=record.compatibility_score,
        required_matched_count=record.required_matched_count,
        required_total_count=record.required_total_count,
        required_coverage_percentage=record.required_coverage_percentage,
        required_weight_applied=record.required_weight_applied,
        preferred_matched_count=record.preferred_matched_count,
        preferred_total_count=record.preferred_total_count,
        preferred_coverage_percentage=record.preferred_coverage_percentage,
        preferred_weight_applied=record.preferred_weight_applied,
    )

    return HistoryDetailResponse(
        id=record.id,
        created_at=record.created_at,
        resume_filename=record.resume_filename,
        resume_char_count=record.resume_char_count,
        job_role=record.job_role,
        job_description=record.job_description,
        job_description_char_count=record.job_description_char_count,
        model_used=record.model_used,
        compatibility=compatibility,
        matching_skills=[SkillMatch(**item) for item in record.matching_skills],
        missing_skills=MissingSkills(**record.missing_skills),
        keyword_analysis=KeywordAnalysis(**record.keyword_analysis),
        resume_strengths=ResumeStrengths(**record.resume_strengths),
        improvement_recommendations=ImprovementRecommendations(
            **record.improvement_recommendations
        ),
        overall_summary=record.overall_summary,
        top_three_priorities=list(record.top_three_priorities),
    )


def delete_analysis(db: Session, analysis_id: str) -> bool:
    """Delete a saved analysis by ID. Returns True if found and deleted."""
    record = db.get(AnalysisRecord, analysis_id)
    if record is None:
        return False
    db.delete(record)
    db.commit()
    return True
