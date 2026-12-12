# CareerMatch AI

**CareerMatch AI** is an AI-powered Resume & Job Description Analyzer built to help job seekers measure compatibility, identify matching and missing skills, and receive actionable recommendations.

> **Current Status — Phase 2 (Backend PDF Extraction & Frontend Connection)**
> FastAPI backend with `GET /api/health` and `POST /api/analyze/preview` (PyMuPDF in-memory PDF extraction and input validation) connected to the React frontend. Gemini AI scoring and database persistence will be added in upcoming phases.

---

## Tech Stack

- **Frontend:** React, Vite, Tailwind CSS, Lucide Icons, Recharts
- **Backend:** Python, FastAPI, PyMuPDF (PDF parsing), Google Gemini API *(upcoming phase)*
- **Database:** SQLite (local development), Supabase PostgreSQL (production) *(upcoming phase)*

---

## Project Structure

```text
careermatch-ai/
├── frontend/          # React + Vite + Tailwind CSS application
├── backend/           # FastAPI backend structure and dependencies
├── docs/              # Architecture notes and phase documentation
├── .gitignore
└── README.md
```

---

## Getting Started (Frontend)

1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```
2. Install dependencies:
   ```bash
   npm install
   ```
3. Start the local development server:
   ```bash
   npm run dev
   ```
4. Open the URL shown in your terminal (typically `http://localhost:5173`).

---

## Environment Variables

- **Frontend:** Copy `frontend/.env.example` to `frontend/.env` when connecting to the backend API. Never store secret API keys in `VITE_*` variables.
- **Backend:** Copy `backend/.env.example` to `backend/.env` and add your `GEMINI_API_KEY` and database credentials in Phase 2.
