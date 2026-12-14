"""FastAPI application entry point for CareerMatch AI (Phase 3)."""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.api.routes import router as api_router

app = FastAPI(
    title=settings.app_name,
    version="0.3.0",
    description="Backend API for CareerMatch AI – Resume & Job Description Analyzer",
)

# Allow the configured Vite frontend origin(s) to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Return concise, readable validation errors when required fields are missing."""
    errors = exc.errors()
    first_error = errors[0] if errors else {}
    field = ".".join(str(part) for part in first_error.get("loc", []) if part != "body")
    msg = first_error.get("msg", "Invalid request input.")
    detail = f"{field}: {msg}" if field else msg

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": detail},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, _exc: Exception) -> JSONResponse:
    """Catch unexpected server errors without leaking internal details."""
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected server error occurred. Please try again."},
    )


app.include_router(api_router, prefix="/api")


@app.get("/", tags=["Health"])
def root():
    """Basic root endpoint to confirm the API server is running."""
    return {
        "service": settings.app_name,
        "status": "ok",
        "phase": "Phase 3 - Gemini AI Analysis",
        "docs_url": "/docs",
    }
