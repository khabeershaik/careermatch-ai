# CareerMatch AI — Architecture Overview

## Phase Roadmap

1. **Phase 1 (Current): Project Initialization & Frontend UI**
   - Clean project directory structure (`frontend/`, `backend/`, `docs/`).
   - React + Vite + Tailwind CSS SaaS interface with client-side validation and clearly labelled placeholder states (no fake AI analysis results).
   - FastAPI backend skeleton and dependency definitions.

2. **Phase 2 (Planned): Backend API & PDF Parsing**
   - FastAPI endpoints for uploading PDF resumes and submitting job descriptions.
   - Text extraction using PyMuPDF (`fitz`).
   - SQLite persistence for local analysis history.

3. **Phase 3 (Planned): Google Gemini Integration**
   - Structured prompt pipeline using `google-genai` on the backend.
   - Matching skills, missing skills, keyword gaps, and actionable improvement suggestions.
   - Secure secret handling via backend `.env` only.

4. **Phase 4 (Planned): Production Persistence & Deployment**
   - Supabase PostgreSQL integration for production storage.
   - Frontend-to-backend integration replacing Phase 1 placeholder states.
