"""Automated tests for CareerMatch AI API endpoints (Phases 2, 3, and 5 auth wiring)."""

from types import SimpleNamespace
from unittest.mock import patch
import fitz  # PyMuPDF
from fastapi.testclient import TestClient
from google import genai
from google.genai import _transformers
from google.genai import errors as genai_errors

from app.core.config import settings
from app.main import app
from app.models.analysis import (
    GeminiQualitativeOutput,
    ImprovementRecommendations,
    ResumeStrengths,
    SkillMatch,
)

client = TestClient(app)

VALID_JD = (
    "We are seeking a Full-Stack Developer proficient in Python, FastAPI, React, "
    "REST APIs, PostgreSQL, and Docker. Preferred: TypeScript and AWS."
)


def make_pdf_bytes(text: str | None = "Jane Doe - Python & React Developer") -> bytes:
    """Create a real in-memory PDF using PyMuPDF for testing."""
    doc = fitz.open()
    page = doc.new_page()
    if text:
        page.insert_text((72, 72), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def make_mock_gemini_output() -> GeminiQualitativeOutput:
    """Structured Gemini qualitative output fixture for mocked /api/analyze tests."""
    return GeminiQualitativeOutput(
        matching_skills=[
            SkillMatch(
                skill="Python",
                reason="Resume lists Python under core programming skills.",
            ),
            SkillMatch(
                skill="FastAPI",
                reason="Resume includes building REST APIs with FastAPI.",
            ),
            SkillMatch(
                skill="React",
                reason="Resume lists React in the technical skills section.",
            ),
            SkillMatch(
                skill="REST APIs",
                reason="Resume lists REST APIs.",
            ),
            SkillMatch(
                skill="TypeScript",
                reason="Resume lists TypeScript.",
            ),
        ],
        resume_strengths=ResumeStrengths(
            relevant_projects=["Built a React + FastAPI task tracker"],
            technical_skills=["Python", "FastAPI", "React", "TypeScript"],
            internships_and_certifications=["Software Engineering Intern"],
            relevant_achievements=["Reduced API latency by 25%"],
        ),
        improvement_recommendations=ImprovementRecommendations(
            general_suggestions=["Add database modeling examples to work bullets."],
            project_description_suggestions=["Mention PostgreSQL or SQL schema design if used."],
            technical_skill_highlights=["Group backend and frontend stacks clearly."],
            missing_experience_suggestions=["Gain hands-on containerization practice with Docker."],
        ),
        overall_summary="Strong match on core Python, FastAPI, and React skills with gaps in PostgreSQL and Docker.",
        top_three_priorities=[
            "Highlight any SQL or PostgreSQL database experience.",
            "Add containerization or deployment details (Docker).",
            "Quantify frontend React project outcomes.",
        ],
    )


def test_health_endpoint_remains_public():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "gemini_configured" in data
    assert "supabase_auth_configured" in data
    assert data["gemini_model"] == settings.gemini_model


def test_gemini_configuration_defaults():
    assert settings.gemini_model
    assert settings.gemini_timeout_seconds > 0


def test_gemini_response_schema_compatible_with_sdk():
    """Ensure GeminiQualitativeOutput has no default values rejected by google-genai t_schema."""
    def _has_default_key(node) -> bool:
        if isinstance(node, dict):
            if "default" in node:
                return True
            return any(_has_default_key(v) for v in node.values())
        if isinstance(node, list):
            return any(_has_default_key(item) for item in node)
        return False

    raw_schema = GeminiQualitativeOutput.model_json_schema()
    assert not _has_default_key(raw_schema)

    sdk_client = genai.Client(api_key="dummy-key-for-schema-check")
    converted = _transformers.t_schema(sdk_client._api_client, GeminiQualitativeOutput)
    assert converted is not None
    assert "matching_skills" in converted.properties


def test_valid_pdf_preview_endpoint(user_a_headers):
    pdf_bytes = make_pdf_bytes("John Smith\nSkills: Python, FastAPI, React, Tailwind CSS")
    response = client.post(
        "/api/analyze/preview",
        headers=user_a_headers,
        files={"resume": ("resume.pdf", pdf_bytes, "application/pdf")},
        data={"job_description": VALID_JD, "job_role": "Full-Stack Developer"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["resume_filename"] == "resume.pdf"
    assert "Python" in data["resume_text"]
    assert data["resume_char_count"] == len(data["resume_text"])
    assert data["job_role"] == "Full-Stack Developer"
    assert data["job_description_char_count"] == len(VALID_JD)


def test_invalid_file_type_extension(user_a_headers):
    response = client.post(
        "/api/analyze/preview",
        headers=user_a_headers,
        files={"resume": ("notes.txt", b"Plain text resume", "text/plain")},
        data={"job_description": VALID_JD},
    )
    assert response.status_code == 400
    assert "pdf" in response.json()["detail"].lower()


def test_empty_pdf(user_a_headers):
    response = client.post(
        "/api/analyze/preview",
        headers=user_a_headers,
        files={"resume": ("empty.pdf", b"", "application/pdf")},
        data={"job_description": VALID_JD},
    )
    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_pdf_larger_than_5mb(user_a_headers):
    oversized_bytes = b"%PDF-1.4\n" + (b"0" * (5 * 1024 * 1024 + 100))
    response = client.post(
        "/api/analyze/preview",
        headers=user_a_headers,
        files={"resume": ("large.pdf", oversized_bytes, "application/pdf")},
        data={"job_description": VALID_JD},
    )
    assert response.status_code == 413
    assert "5 mb" in response.json()["detail"].lower()


def test_job_description_too_short(user_a_headers):
    pdf_bytes = make_pdf_bytes()
    response = client.post(
        "/api/analyze/preview",
        headers=user_a_headers,
        files={"resume": ("resume.pdf", pdf_bytes, "application/pdf")},
        data={"job_description": "Too short"},
    )
    assert response.status_code == 422
    assert "50" in response.json()["detail"]


def test_corrupted_pdf(user_a_headers):
    corrupted_bytes = b"%PDF-1.4\n%corrupted-content-without-valid-xref-or-pages"
    response = client.post(
        "/api/analyze/preview",
        headers=user_a_headers,
        files={"resume": ("broken.pdf", corrupted_bytes, "application/pdf")},
        data={"job_description": VALID_JD},
    )
    assert response.status_code == 400
    assert "corrupted" in response.json()["detail"].lower()


def test_scanned_pdf_without_text(user_a_headers):
    blank_pdf_bytes = make_pdf_bytes(text=None)
    response = client.post(
        "/api/analyze/preview",
        headers=user_a_headers,
        files={"resume": ("scanned.pdf", blank_pdf_bytes, "application/pdf")},
        data={"job_description": VALID_JD},
    )
    assert response.status_code == 422
    assert "scanned" in response.json()["detail"].lower()


def test_analyze_rejects_invalid_pdf(user_a_headers):
    response = client.post(
        "/api/analyze",
        headers=user_a_headers,
        files={"resume": ("notes.txt", b"not a pdf", "text/plain")},
        data={"job_description": VALID_JD},
    )
    assert response.status_code == 400
    assert "pdf" in response.json()["detail"].lower()


def test_analyze_missing_api_key(monkeypatch, user_a_headers):
    monkeypatch.setattr(settings, "gemini_api_key", "")
    pdf_bytes = make_pdf_bytes()
    response = client.post(
        "/api/analyze",
        headers=user_a_headers,
        files={"resume": ("resume.pdf", pdf_bytes, "application/pdf")},
        data={"job_description": VALID_JD},
    )
    assert response.status_code == 503
    detail = response.json()["detail"]
    assert "gemini_api_key" in detail.lower()


def test_analyze_success_with_mocked_gemini(monkeypatch, user_a_headers):
    monkeypatch.setattr(settings, "gemini_api_key", "fake-test-key-for-mock")
    mock_output = make_mock_gemini_output()
    pdf_bytes = make_pdf_bytes(
        "Jane Doe\nSkills: Python, FastAPI, React, REST APIs, TypeScript"
    )

    with patch(
        "app.services.gemini_service._call_gemini_sync",
        return_value=mock_output,
    ):
        response = client.post(
            "/api/analyze",
            headers=user_a_headers,
            files={"resume": ("jane_resume.pdf", pdf_bytes, "application/pdf")},
            data={"job_description": VALID_JD, "job_role": "Full-Stack Developer"},
        )

    assert response.status_code == 200
    data = response.json()

    # Required: 4/6 * 70 = 46.67; Preferred: 1/2 * 30 = 15 -> 61.67 -> 62
    assert data["compatibility"]["score"] == 62
    assert data["compatibility"]["label"] == "Estimated Resume–Job Compatibility"
    assert len(data["matching_skills"]) == 5
    assert data["missing_skills"]["required"] == ["PostgreSQL", "Docker"]
    assert data["missing_skills"]["preferred"] == ["AWS"]
    assert data["keyword_analysis"]["coverage_percentage"] == 62
    assert len(data["top_three_priorities"]) == 3
    assert "fake-test-key-for-mock" not in response.text


def test_analyze_handles_gemini_rate_limit(monkeypatch, user_a_headers):
    secret = "secret-key-should-never-leak"
    monkeypatch.setattr(settings, "gemini_api_key", secret)
    pdf_bytes = make_pdf_bytes()

    fake_response = SimpleNamespace(
        body_segments=[{"error": {"message": f"Quota exceeded for {secret}", "status": "RESOURCE_EXHAUSTED"}}]
    )
    api_error = genai_errors.APIError(429, fake_response)
    with patch(
        "app.services.gemini_service._call_gemini_sync",
        side_effect=api_error,
    ):
        response = client.post(
            "/api/analyze",
            headers=user_a_headers,
            files={"resume": ("resume.pdf", pdf_bytes, "application/pdf")},
            data={"job_description": VALID_JD},
        )

    assert response.status_code == 429
    detail = response.json()["detail"]
    assert "rate limit" in detail.lower()
    assert secret not in detail


def test_analyze_handles_gemini_timeout(monkeypatch, user_a_headers):
    monkeypatch.setattr(settings, "gemini_api_key", "fake-test-key-for-mock")
    pdf_bytes = make_pdf_bytes()

    with patch(
        "app.services.gemini_service._call_gemini_sync",
        side_effect=TimeoutError("Request timed out"),
    ):
        response = client.post(
            "/api/analyze",
            headers=user_a_headers,
            files={"resume": ("resume.pdf", pdf_bytes, "application/pdf")},
            data={"job_description": VALID_JD},
        )

    assert response.status_code == 504
    assert "timed out" in response.json()["detail"].lower()


def test_analyze_handles_gemini_model_not_found(monkeypatch, user_a_headers):
    secret = "secret-key-should-never-leak"
    monkeypatch.setattr(settings, "gemini_api_key", secret)
    monkeypatch.setattr(settings, "gemini_model", "deprecated-model")
    pdf_bytes = make_pdf_bytes()

    fake_response = SimpleNamespace(
        body_segments=[{"error": {"message": "Model not found", "status": "NOT_FOUND"}}]
    )
    api_error = genai_errors.APIError(404, fake_response)
    with patch(
        "app.services.gemini_service._call_gemini_sync",
        side_effect=api_error,
    ):
        response = client.post(
            "/api/analyze",
            headers=user_a_headers,
            files={"resume": ("resume.pdf", pdf_bytes, "application/pdf")},
            data={"job_description": VALID_JD},
        )

    assert response.status_code == 502
    detail = response.json()["detail"]
    assert "gemini_model" in detail.lower()
    assert secret not in detail


def test_analyze_handles_malformed_gemini_response(monkeypatch, user_a_headers):
    monkeypatch.setattr(settings, "gemini_api_key", "fake-test-key-for-mock")
    pdf_bytes = make_pdf_bytes()

    with patch(
        "app.services.gemini_service._call_gemini_sync",
        side_effect=ValueError("Invalid JSON from Gemini"),
    ):
        response = client.post(
            "/api/analyze",
            headers=user_a_headers,
            files={"resume": ("resume.pdf", pdf_bytes, "application/pdf")},
            data={"job_description": VALID_JD},
        )

    assert response.status_code == 502
    assert "unexpected response format" in response.json()["detail"].lower()


def test_job_description_exceeds_max_length_returns_422(user_a_headers):
    oversized_jd = "Python FastAPI React " * 1000  # 21,000 chars > 20,000 limit
    pdf_bytes = make_pdf_bytes()

    with patch("app.api.routes.analyze_with_gemini") as mock_gemini, patch(
        "app.api.routes.save_analysis"
    ) as mock_save:
        preview_resp = client.post(
            "/api/analyze/preview",
            headers=user_a_headers,
            files={"resume": ("resume.pdf", pdf_bytes, "application/pdf")},
            data={"job_description": oversized_jd},
        )
        analyze_resp = client.post(
            "/api/analyze",
            headers=user_a_headers,
            files={"resume": ("resume.pdf", pdf_bytes, "application/pdf")},
            data={"job_description": oversized_jd},
        )

    assert preview_resp.status_code == 422
    assert "20000" in preview_resp.json()["detail"]
    assert analyze_resp.status_code == 422
    assert "20000" in analyze_resp.json()["detail"]
    mock_gemini.assert_not_called()
    mock_save.assert_not_called()


def test_job_role_exceeds_max_length_returns_422(user_a_headers):
    long_role = "R" * 256
    pdf_bytes = make_pdf_bytes()

    with patch("app.api.routes.analyze_with_gemini") as mock_gemini, patch(
        "app.api.routes.save_analysis"
    ) as mock_save:
        preview_resp = client.post(
            "/api/analyze/preview",
            headers=user_a_headers,
            files={"resume": ("resume.pdf", pdf_bytes, "application/pdf")},
            data={"job_description": VALID_JD, "job_role": long_role},
        )
        analyze_resp = client.post(
            "/api/analyze",
            headers=user_a_headers,
            files={"resume": ("resume.pdf", pdf_bytes, "application/pdf")},
            data={"job_description": VALID_JD, "job_role": long_role},
        )

    assert preview_resp.status_code == 422
    assert "255" in preview_resp.json()["detail"]
    assert analyze_resp.status_code == 422
    assert "255" in analyze_resp.json()["detail"]
    mock_gemini.assert_not_called()
    mock_save.assert_not_called()


def test_resume_filename_sanitized_to_basename(user_a_headers):
    pdf_bytes = make_pdf_bytes("Jane Doe - Python")

    posix_resp = client.post(
        "/api/analyze/preview",
        headers=user_a_headers,
        files={"resume": ("../../etc/passwd/my_resume.pdf", pdf_bytes, "application/pdf")},
        data={"job_description": VALID_JD},
    )
    windows_resp = client.post(
        "/api/analyze/preview",
        headers=user_a_headers,
        files={"resume": (r"C:\Users\Alice\Documents\final_cv.pdf", pdf_bytes, "application/pdf")},
        data={"job_description": VALID_JD},
    )

    assert posix_resp.status_code == 200
    assert posix_resp.json()["resume_filename"] == "my_resume.pdf"
    assert windows_resp.status_code == 200
    assert windows_resp.json()["resume_filename"] == "final_cv.pdf"


def test_resume_filename_exceeds_max_length_returns_422(user_a_headers):
    long_filename = ("a" * 252) + ".pdf"  # 256 chars > 255 limit
    pdf_bytes = make_pdf_bytes()

    with patch("app.api.routes.analyze_with_gemini") as mock_gemini, patch(
        "app.api.routes.save_analysis"
    ) as mock_save:
        preview_resp = client.post(
            "/api/analyze/preview",
            headers=user_a_headers,
            files={"resume": (long_filename, pdf_bytes, "application/pdf")},
            data={"job_description": VALID_JD},
        )
        analyze_resp = client.post(
            "/api/analyze",
            headers=user_a_headers,
            files={"resume": (long_filename, pdf_bytes, "application/pdf")},
            data={"job_description": VALID_JD},
        )

    assert preview_resp.status_code == 422
    assert "255" in preview_resp.json()["detail"]
    assert analyze_resp.status_code == 422
    assert "255" in analyze_resp.json()["detail"]
    mock_gemini.assert_not_called()
    mock_save.assert_not_called()


def test_boundary_max_lengths_accepted(user_a_headers):
    pdf_bytes = make_pdf_bytes("Jane Doe - Python FastAPI")
    max_role = "E" * 255
    max_filename = ("f" * 251) + ".pdf"  # exactly 255 chars
    max_jd = "Python FastAPI React " * 952 + "x" * 8  # exactly 20,000 chars
    assert len(max_jd) == 20_000

    response = client.post(
        "/api/analyze/preview",
        headers=user_a_headers,
        files={"resume": (f"dir/sub/{max_filename}", pdf_bytes, "application/pdf")},
        data={"job_description": max_jd, "job_role": max_role},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["job_role"] == max_role
    assert data["resume_filename"] == max_filename
    assert data["job_description_char_count"] == 20_000


def test_unhandled_exception_handler_logs_error_and_returns_generic_500(
    caplog, user_a_headers
):
    secret_detail = "internal-db-secret-failure-12345"
    safe_client = TestClient(app, raise_server_exceptions=False)

    with caplog.at_level("ERROR", logger="app.main"), patch(
        "app.api.routes.list_analyses",
        side_effect=RuntimeError(secret_detail),
    ):
        response = safe_client.get("/api/history", headers=user_a_headers)

    assert response.status_code == 500
    assert response.json() == {
        "detail": "An unexpected server error occurred. Please try again."
    }
    assert secret_detail not in response.text
    assert "Traceback" not in response.text
    assert any(
        record.message == "Unhandled server error." and record.exc_info is not None
        for record in caplog.records
    )
