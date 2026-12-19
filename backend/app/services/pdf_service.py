"""Service for validating uploaded PDF resumes and extracting text with PyMuPDF.

All processing happens strictly in memory—uploaded files are never saved to disk.
"""

from dataclasses import dataclass
from typing import Optional
import fitz  # PyMuPDF
from fastapi import HTTPException, UploadFile, status

from app.core.config import settings

ALLOWED_PDF_CONTENT_TYPES = {
    "application/pdf",
    "application/x-pdf",
    "application/octet-stream",  # Some browsers/clients send this; verified via %PDF- magic bytes
}


@dataclass
class ExtractedResume:
    """Container for validated resume filename and extracted text."""

    filename: str
    text: str
    char_count: int


def sanitize_pdf_filename(raw_filename: Optional[str]) -> str:
    """Strip directory components (POSIX and Windows) to return a safe basename."""
    cleaned = (raw_filename or "").strip()
    if not cleaned:
        return ""
    return cleaned.replace("\\", "/").rsplit("/", 1)[-1].strip()


async def extract_text_from_pdf(upload_file: UploadFile) -> ExtractedResume:
    """Validate an uploaded PDF file in memory and extract its text using PyMuPDF."""
    filename = sanitize_pdf_filename(upload_file.filename)
    if not filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Resume filename is missing. Please upload a valid PDF file.",
        )

    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file type. Only PDF (.pdf) files are accepted.",
        )

    if len(filename) > settings.max_resume_filename_length:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Resume filename must not exceed {settings.max_resume_filename_length} "
                f"characters (received {len(filename)})."
            ),
        )

    content_type = (upload_file.content_type or "").lower()
    if content_type and content_type not in ALLOWED_PDF_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file content type. Please upload a valid PDF file.",
        )

    # Read up to max size + 1 byte to reject oversized uploads cleanly without buffering huge files
    file_bytes = await upload_file.read(settings.max_pdf_size_bytes + 1)
    if len(file_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded PDF file is empty.",
        )

    if len(file_bytes) > settings.max_pdf_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="PDF file is too large. Maximum allowed size is 5 MB.",
        )

    # Verify the PDF magic header (%PDF-) to catch non-PDF files renamed to .pdf
    if not file_bytes.lstrip().startswith(b"%PDF-"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is not a valid PDF document.",
        )

    try:
        with fitz.open(stream=file_bytes, filetype="pdf") as doc:
            if doc.needs_pass:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Password-protected PDFs are not supported. Please upload an unlocked PDF.",
                )

            pages_text: list[str] = []
            for page in doc:
                page_text = page.get_text("text").strip()
                if page_text:
                    pages_text.append(page_text)

            extracted_text = "\n\n".join(pages_text).strip()
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not read the PDF file. It may be corrupted or malformed.",
        ) from exc

    if not extracted_text:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "No extractable text was found in this PDF. It appears to be a scanned "
                "or image-only PDF. Please upload a text-based PDF resume."
            ),
        )

    return ExtractedResume(
        filename=filename,
        text=extracted_text,
        char_count=len(extracted_text),
    )
