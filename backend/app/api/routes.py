"""API route definitions (Phase 1 placeholder routes)."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/health", tags=["Health"])
def health_check():
    """Health check endpoint for monitoring and local verification."""
    return {
        "status": "healthy",
        "gemini_configured": False,
        "message": "Backend skeleton ready. AI analysis will be added in Phase 2+.",
    }
