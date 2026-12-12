"""API route definitions for CareerMatch AI (Phase 2)."""

from typing import Optional
from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.core.config import settings
from app.models.analysis import AnalyzePreviewResponse, HealthResponse
from app.services.pdf_service import extract_text_from_pdf

router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["Health"])
def health_check() -> HealthResponse:
    """Health check endpoint for monitoring and local verification."""
    return HealthResponse(
        status="healthy",
        phase="Phase 2 - PDF Extraction",
        gemini_configured=False,
        message="Backend API is running. PDF extraction is ready; Gemini AI comes in Phase 3.",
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
    """Validate inputs and extract text from the uploaded PDF resume.

    Does not generate compatibility scores or AI recommendations yet.
    """
    cleaned_jd = job_description.strip()
    if len(cleaned_jd) < settings.min_job_description_length:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Job description must contain at least {settings.min_job_description_length} "
                f"characters (received {len(cleaned_jd)})."
            ),
        )

    extracted = await extract_text_from_pdf(resume)
    cleaned_role = (job_role or "").strip() or "Unspecified Role"

    return AnalyzePreviewResponse(
        resume_text=extracted.text,
        resume_filename=extracted.filename,
        resume_char_count=extracted.char_count,
        job_role=cleaned_role,
        job_description_char_count=len(cleaned_jd),
        message="Inputs validated and resume text extracted successfully. Ready for AI analysis.",
    )
