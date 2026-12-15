"""Pydantic schemas for CareerMatch AI API endpoints and Gemini structured output."""

from datetime import datetime
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Response schema for GET /api/health."""

    status: str
    phase: str
    gemini_configured: bool
    supabase_auth_configured: bool
    gemini_model: str
    message: str


class DatabaseReadinessResponse(BaseModel):
    """Sanitized response schema for GET /api/health/db."""

    status: str
    database_connected: bool
    dialect: str
    auto_init_db: bool
    message: str


class AnalyzePreviewResponse(BaseModel):
    """Response schema for POST /api/analyze/preview (Phase 2 extraction preview)."""

    resume_text: str
    resume_filename: str
    resume_char_count: int
    job_role: str
    job_description_char_count: int
    message: str


class SkillMatch(BaseModel):
    """A skill matched between the resume and job description."""

    skill: str = Field(..., description="Skill name found in both resume and job description.")
    reason: str = Field(..., description="Brief evidence-based explanation of why it matches.")


class MissingSkills(BaseModel):
    """Skills requested in the job description that are missing from the resume."""

    required: list[str] = Field(default_factory=list)
    preferred: list[str] = Field(default_factory=list)


class KeywordAnalysis(BaseModel):
    """Keyword comparison between the job description and the resume."""

    important_keywords: list[str]
    matched_keywords: list[str]
    missing_keywords: list[str]
    coverage_percentage: int = Field(..., ge=0, le=100)


class ResumeStrengths(BaseModel):
    """Strengths identified strictly from the provided resume text."""

    relevant_projects: list[str]
    technical_skills: list[str]
    internships_and_certifications: list[str]
    relevant_achievements: list[str]


class ImprovementRecommendations(BaseModel):
    """Actionable suggestions to tailor the resume to the target role."""

    general_suggestions: list[str]
    project_description_suggestions: list[str]
    technical_skill_highlights: list[str]
    missing_experience_suggestions: list[str]


class GeminiQualitativeOutput(BaseModel):
    """Structured JSON schema requested from Gemini (qualitative fields only, no defaults).

    Numerical skill counts, matched/missing lists, and compatibility scores are
    computed deterministically in Python and cannot be altered by Gemini.
    """

    matching_skills: list[SkillMatch]
    resume_strengths: ResumeStrengths
    improvement_recommendations: ImprovementRecommendations
    overall_summary: str
    top_three_priorities: list[str]


class GeminiAnalysisOutput(BaseModel):
    """Combined structured analysis payload used internally for scoring and persistence."""

    matching_skills: list[SkillMatch]
    required_skills_matched: list[str]
    required_skills_missing: list[str]
    preferred_skills_matched: list[str]
    preferred_skills_missing: list[str]
    keyword_analysis: KeywordAnalysis
    resume_strengths: ResumeStrengths
    improvement_recommendations: ImprovementRecommendations
    overall_summary: str
    top_three_priorities: list[str]


class CompatibilityScore(BaseModel):
    """Backend-calculated compatibility score and transparent breakdown."""

    score: int = Field(..., ge=0, le=100)
    label: str = "Estimated Resume–Job Compatibility"
    disclaimer: str = (
        "This is an indicative project-generated estimate, not an official ATS "
        "score or a guarantee of selection."
    )
    required_matched_count: int = Field(..., ge=0)
    required_total_count: int = Field(..., ge=0)
    required_coverage_percentage: int = Field(..., ge=0, le=100)
    required_weight_applied: int = Field(..., ge=0, le=100)
    preferred_matched_count: int = Field(..., ge=0)
    preferred_total_count: int = Field(..., ge=0)
    preferred_coverage_percentage: int = Field(..., ge=0, le=100)
    preferred_weight_applied: int = Field(..., ge=0, le=100)


class AnalyzeResponse(BaseModel):
    """Complete structured response returned by POST /api/analyze."""

    id: str
    created_at: datetime
    resume_filename: str
    resume_char_count: int
    job_role: str
    job_description_char_count: int
    model_used: str
    compatibility: CompatibilityScore
    matching_skills: list[SkillMatch]
    missing_skills: MissingSkills
    keyword_analysis: KeywordAnalysis
    resume_strengths: ResumeStrengths
    improvement_recommendations: ImprovementRecommendations
    overall_summary: str
    top_three_priorities: list[str]
    message: str


class HistoryItemSummary(BaseModel):
    """Compact record summary returned by GET /api/history."""

    id: str
    job_role: str
    resume_filename: str
    compatibility_score: int = Field(..., ge=0, le=100)
    required_matched_count: int = Field(..., ge=0)
    required_total_count: int = Field(..., ge=0)
    preferred_matched_count: int = Field(..., ge=0)
    preferred_total_count: int = Field(..., ge=0)
    model_used: str
    created_at: datetime


class HistoryListResponse(BaseModel):
    """Response schema for GET /api/history."""

    items: list[HistoryItemSummary]
    total: int


class HistoryDetailResponse(BaseModel):
    """Full saved analysis report returned by GET /api/history/{analysis_id}."""

    id: str
    created_at: datetime
    resume_filename: str
    resume_char_count: int
    job_role: str
    job_description: str
    job_description_char_count: int
    model_used: str
    compatibility: CompatibilityScore
    matching_skills: list[SkillMatch]
    missing_skills: MissingSkills
    keyword_analysis: KeywordAnalysis
    resume_strengths: ResumeStrengths
    improvement_recommendations: ImprovementRecommendations
    overall_summary: str
    top_three_priorities: list[str]


class DeleteHistoryResponse(BaseModel):
    """Response schema for DELETE /api/history/{analysis_id}."""

    id: str
    message: str
