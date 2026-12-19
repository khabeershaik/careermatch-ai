"""API route definitions for CareerMatch AI (Phase 5 - Authenticated User History)."""

import logging
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.auth import AuthenticatedUser, get_current_user
from app.core.config import settings
from app.db.database import check_database_readiness, get_db
from app.models.analysis import (
    AnalyzePreviewResponse,
    AnalyzeResponse,
    DatabaseReadinessResponse,
    DeleteHistoryResponse,
    HealthResponse,
    HistoryDetailResponse,
    HistoryListResponse,
    MissingSkills,
)
from app.services.gemini_service import analyze_with_gemini
from app.services.history_service import (
    delete_analysis,
    get_analysis_detail,
    list_analyses,
    save_analysis,
)
from app.services.pdf_service import extract_text_from_pdf
from app.services.scoring_service import (
    build_verified_analysis,
    calculate_compatibility_score,
)
from app.services.skill_matcher import match_resume_to_job_description

router = APIRouter()
logger = logging.getLogger(__name__)


def _validate_job_description(job_description: str) -> str:
    """Trim and enforce minimum and maximum length for job description text."""
    cleaned_jd = job_description.strip()
    if len(cleaned_jd) < settings.min_job_description_length:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Job description must contain at least {settings.min_job_description_length} "
                f"characters (received {len(cleaned_jd)})."
            ),
        )
    if len(cleaned_jd) > settings.max_job_description_length:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Job description must not exceed {settings.max_job_description_length} "
                f"characters (received {len(cleaned_jd)})."
            ),
        )
    return cleaned_jd


def _validate_job_role(job_role: Optional[str]) -> str:
    """Trim job role, enforce maximum length, and default blank input."""
    cleaned_role = (job_role or "").strip()
    if len(cleaned_role) > settings.max_job_role_length:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Job role must not exceed {settings.max_job_role_length} "
                f"characters (received {len(cleaned_role)})."
            ),
        )
    return cleaned_role or "Unspecified Role"


@router.get("/health", response_model=HealthResponse, tags=["Health"])
def health_check() -> HealthResponse:
    """Public health check endpoint for monitoring and local verification."""
    gemini_ready = settings.is_gemini_configured
    auth_ready = settings.is_supabase_url_configured
    return HealthResponse(
        status="healthy",
        phase="Phase 5 - Authenticated User History",
        gemini_configured=gemini_ready,
        supabase_auth_configured=auth_ready,
        gemini_model=settings.gemini_model,
        message=(
            "Backend API, database, authentication, and Gemini AI configuration are ready."
            if gemini_ready and auth_ready
            else "Backend API is running. Check /api/health flags for environment readiness."
        ),
    )


@router.get(
    "/health/db",
    response_model=DatabaseReadinessResponse,
    tags=["Health"],
)
def database_readiness(db: Session = Depends(get_db)) -> DatabaseReadinessResponse:
    """Public database readiness probe executing SELECT 1 with sanitized errors."""
    try:
        dialect = check_database_readiness(db)
    except Exception as exc:
        logger.warning("Database readiness check failed (%s).", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is currently unavailable.",
        ) from exc

    return DatabaseReadinessResponse(
        status="ready",
        database_connected=True,
        dialect=dialect,
        auto_init_db=settings.auto_init_db,
        message="Database connection verified.",
    )


@router.post(
    "/analyze/preview",
    response_model=AnalyzePreviewResponse,
    tags=["Analysis"],
)
async def analyze_preview(
    resume: UploadFile = File(..., description="Resume file in PDF format (max 5 MB)"),
    job_description: str = Form(..., description="Target job description (min 50 characters)"),
    job_role: Optional[str] = Form(default=None, description="Optional target job title"),
    _current_user: AuthenticatedUser = Depends(get_current_user),
) -> AnalyzePreviewResponse:
    """Validate inputs and extract text from the uploaded PDF resume."""
    cleaned_jd = _validate_job_description(job_description)
    cleaned_role = _validate_job_role(job_role)
    extracted = await extract_text_from_pdf(resume)

    return AnalyzePreviewResponse(
        resume_text=extracted.text,
        resume_filename=extracted.filename,
        resume_char_count=extracted.char_count,
        job_role=cleaned_role,
        job_description_char_count=len(cleaned_jd),
        message="Inputs validated and resume text extracted successfully. Ready for AI analysis.",
    )


@router.post(
    "/analyze",
    response_model=AnalyzeResponse,
    tags=["Analysis"],
)
async def analyze_resume(
    resume: UploadFile = File(..., description="Resume file in PDF format (max 5 MB)"),
    job_description: str = Form(..., description="Target job description (min 50 characters)"),
    job_role: Optional[str] = Form(default=None, description="Optional target job title"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalyzeResponse:
    """Extract PDF text, run Gemini AI analysis, score compatibility, and save for user."""
    # 1. Validate text inputs before PDF parsing, AI processing, or persistence
    cleaned_jd = _validate_job_description(job_description)
    cleaned_role = _validate_job_role(job_role)

    # 2. Validate uploaded PDF and extract text using PyMuPDF
    extracted = await extract_text_from_pdf(resume)

    # 4. Deterministic Python skill extraction, matching, and compatibility scoring
    skill_match = match_resume_to_job_description(
        resume_text=extracted.text,
        job_description=cleaned_jd,
    )
    compatibility = calculate_compatibility_score(
        required_matched=skill_match.required_matched,
        required_missing=skill_match.required_missing,
        preferred_matched=skill_match.preferred_matched,
        preferred_missing=skill_match.preferred_missing,
    )

    # 5. Send verified skill results to Gemini for qualitative explanations only
    qualitative = await analyze_with_gemini(
        resume_text=extracted.text,
        job_description=cleaned_jd,
        job_role=cleaned_role,
        skill_match=skill_match,
    )
    verified = build_verified_analysis(skill_match, qualitative)

    # 6. Persist analysis scoped strictly to the verified authenticated user
    saved = save_analysis(
        db,
        user_id=current_user.id,
        job_role=cleaned_role,
        resume_filename=extracted.filename,
        resume_char_count=extracted.char_count,
        job_description=cleaned_jd,
        job_description_char_count=len(cleaned_jd),
        model_used=settings.gemini_model,
        compatibility=compatibility,
        normalized=verified,
    )

    return AnalyzeResponse(
        id=saved.id,
        created_at=saved.created_at,
        resume_filename=extracted.filename,
        resume_char_count=extracted.char_count,
        job_role=cleaned_role,
        job_description_char_count=len(cleaned_jd),
        model_used=settings.gemini_model,
        compatibility=compatibility,
        matching_skills=verified.matching_skills,
        missing_skills=MissingSkills(
            required=verified.required_skills_missing,
            preferred=verified.preferred_skills_missing,
        ),
        keyword_analysis=verified.keyword_analysis,
        resume_strengths=verified.resume_strengths,
        improvement_recommendations=verified.improvement_recommendations,
        overall_summary=verified.overall_summary,
        top_three_priorities=verified.top_three_priorities,
        message="Resume analysis completed and saved successfully.",
    )


@router.get("/history", response_model=HistoryListResponse, tags=["History"])
def get_history(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HistoryListResponse:
    """Return saved resume analyses belonging to the authenticated user, newest first."""
    items = list_analyses(db, user_id=current_user.id)
    return HistoryListResponse(items=items, total=len(items))


@router.get(
    "/history/{analysis_id}",
    response_model=HistoryDetailResponse,
    tags=["History"],
)
def get_history_item(
    analysis_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HistoryDetailResponse:
    """Retrieve one complete saved analysis report owned by the authenticated user."""
    cleaned_id = analysis_id.strip()
    if not cleaned_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Analysis ID is required.",
        )

    detail = get_analysis_detail(db, cleaned_id, user_id=current_user.id)
    if detail is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis record not found.",
        )
    return detail


@router.delete(
    "/history/{analysis_id}",
    response_model=DeleteHistoryResponse,
    tags=["History"],
)
def delete_history_item(
    analysis_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DeleteHistoryResponse:
    """Delete one saved analysis record owned by the authenticated user."""
    cleaned_id = analysis_id.strip()
    if not cleaned_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Analysis ID is required.",
        )

    deleted = delete_analysis(db, cleaned_id, user_id=current_user.id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis record not found.",
        )
    return DeleteHistoryResponse(
        id=cleaned_id,
        message="Analysis record deleted successfully.",
    )
