"""Pydantic response schemas for Phase 2 API endpoints."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response schema for GET /api/health."""

    status: str
    phase: str
    gemini_configured: bool
    message: str


class AnalyzePreviewResponse(BaseModel):
    """Response schema for POST /api/analyze/preview (no AI scores yet)."""

    resume_text: str
    resume_filename: str
    resume_char_count: int
    job_role: str
    job_description_char_count: int
    message: str
