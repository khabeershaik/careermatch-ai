"""API route definitions for CareerMatch AI (Phase 3)."""

from typing import Optional
from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.core.config import settings
from app.models.analysis import (
    AnalyzePreviewResponse,
    AnalyzeResponse,
    HealthResponse,
    MissingSkills,
)
from app.services.gemini_service import analyze_with_gemini
from app.services.pdf_service import extract_text_from_pdf
from app.services.scoring_service import (
    calculate_compatibility_score,
    normalize_gemini_output,
)

router = APIRouter()


def _validate_job_description(job_description: str) -> str:
    """Trim and enforce minimum length for job description text."""
    cleaned_jd = job_description.strip()
    if len(cleaned_jd) < settings.min_job_description_length:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Job description must contain at least {settings.min_job_description_length} "
                f"characters (received {len(cleaned_jd)})."
            ),
        )
    return cleaned_jd


@router.get("/health", response_model=HealthResponse, tags=["Health"])
def health_check() -> HealthResponse:
    """Health check endpoint for monitoring and local verification."""
    configured = settings.is_gemini_configured
    return HealthResponse(
        status="healthy",
        phase="Phase 3 - Gemini AI Analysis",
        gemini_configured=configured,
        gemini_model=settings.gemini_model,
        message=(
            "Backend API and Gemini AI configuration are ready."
            if configured
            else "Backend API is running, but GEMINI_API_KEY is not configured yet."
        ),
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
) -> AnalyzePreviewResponse:
    """Phase 2 endpoint: validate inputs and extract text from the uploaded PDF resume."""
    extracted = await extract_text_from_pdf(resume)
    cleaned_jd = _validate_job_description(job_description)
    cleaned_role = (job_role or "").strip() or "Unspecified Role"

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
) -> AnalyzeResponse:
    """Phase 3 endpoint: extract PDF text, run Gemini AI analysis, and compute compatibility score."""
    # 1 & 2. Validate uploaded PDF and extract text using PyMuPDF
    extracted = await extract_text_from_pdf(resume)

    # 3. Validate job description
    cleaned_jd = _validate_job_description(job_description)
    cleaned_role = (job_role or "").strip() or "Unspecified Role"

    # 4 & 5. Send extracted content to Gemini and validate structured JSON output
    raw_analysis = await analyze_with_gemini(
        resume_text=extracted.text,
        job_description=cleaned_jd,
        job_role=cleaned_role,
    )
    normalized = normalize_gemini_output(raw_analysis)

    # 6. Calculate explainable compatibility score on the backend
    compatibility = calculate_compatibility_score(
        required_matched=normalized.required_skills_matched,
        required_missing=normalized.required_skills_missing,
        preferred_matched=normalized.preferred_skills_matched,
        preferred_missing=normalized.preferred_skills_missing,
    )

    # 7. Return complete structured analysis
    return AnalyzeResponse(
        resume_filename=extracted.filename,
        resume_char_count=extracted.char_count,
        job_role=cleaned_role,
        job_description_char_count=len(cleaned_jd),
        model_used=settings.gemini_model,
        compatibility=compatibility,
        matching_skills=normalized.matching_skills,
        missing_skills=MissingSkills(
            required=normalized.required_skills_missing,
            preferred=normalized.preferred_skills_missing,
        ),
        keyword_analysis=normalized.keyword_analysis,
        resume_strengths=normalized.resume_strengths,
        improvement_recommendations=normalized.improvement_recommendations,
        overall_summary=normalized.overall_summary,
        top_three_priorities=normalized.top_three_priorities,
        message="Resume analysis completed successfully.",
    )
