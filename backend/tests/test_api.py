"""Automated tests for CareerMatch AI Phase 2 endpoints and PDF extraction."""

import fitz  # PyMuPDF
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

VALID_JD = (
    "We are seeking a Full-Stack Developer proficient in React, Python, FastAPI, "
    "REST APIs, and SQL databases to build modern web applications."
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


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["gemini_configured"] is False


def test_valid_pdf_upload():
    pdf_bytes = make_pdf_bytes("John Smith\nSkills: Python, FastAPI, React, Tailwind CSS")
    response = client.post(
        "/api/analyze/preview",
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
    assert "ready" in data["message"].lower()


def test_invalid_file_type_extension():
    response = client.post(
        "/api/analyze/preview",
        files={"resume": ("notes.txt", b"Plain text resume", "text/plain")},
        data={"job_description": VALID_JD},
    )
    assert response.status_code == 400
    assert "pdf" in response.json()["detail"].lower()


def test_empty_pdf():
    response = client.post(
        "/api/analyze/preview",
        files={"resume": ("empty.pdf", b"", "application/pdf")},
        data={"job_description": VALID_JD},
    )
    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_pdf_larger_than_5mb():
    oversized_bytes = b"%PDF-1.4\n" + (b"0" * (5 * 1024 * 1024 + 100))
    response = client.post(
        "/api/analyze/preview",
        files={"resume": ("large.pdf", oversized_bytes, "application/pdf")},
        data={"job_description": VALID_JD},
    )
    assert response.status_code == 413
    assert "5 mb" in response.json()["detail"].lower()


def test_job_description_too_short():
    pdf_bytes = make_pdf_bytes()
    response = client.post(
        "/api/analyze/preview",
        files={"resume": ("resume.pdf", pdf_bytes, "application/pdf")},
        data={"job_description": "Too short"},
    )
    assert response.status_code == 422
    assert "50" in response.json()["detail"]


def test_corrupted_pdf():
    corrupted_bytes = b"%PDF-1.4\n%corrupted-content-without-valid-xref-or-pages"
    response = client.post(
        "/api/analyze/preview",
        files={"resume": ("broken.pdf", corrupted_bytes, "application/pdf")},
        data={"job_description": VALID_JD},
    )
    assert response.status_code == 400
    assert "corrupted" in response.json()["detail"].lower()


def test_scanned_pdf_without_text():
    blank_pdf_bytes = make_pdf_bytes(text=None)
    response = client.post(
        "/api/analyze/preview",
        files={"resume": ("scanned.pdf", blank_pdf_bytes, "application/pdf")},
        data={"job_description": VALID_JD},
    )
    assert response.status_code == 422
    assert "scanned" in response.json()["detail"].lower()
