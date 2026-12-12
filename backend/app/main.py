"""FastAPI application entry point for CareerMatch AI.

Phase 1 provides a minimal, runnable skeleton with a health check endpoint.
Resume parsing, database persistence, and Gemini AI integration will be
added in later phases.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.routes import router as api_router

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Backend API for CareerMatch AI – Resume & Job Description Analyzer",
)

# Allow the local Vite frontend to communicate with this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")


@app.get("/", tags=["Health"])
def root():
    """Basic root endpoint to confirm the API server is running."""
    return {
        "service": settings.app_name,
        "status": "ok",
        "phase": "Phase 1 - Skeleton",
    }
