# CareerMatch AI

**CareerMatch AI** is a full-stack AI-powered resume and job description analyzer. Users upload a text-based PDF resume, paste a target job description, and receive a deterministic compatibility score, matched and missing skill breakdowns, keyword coverage, and Gemini-powered qualitative feedback—saved privately to their account history.

---

## Problem Statement

Job seekers often struggle to tell how well their resume matches a specific job posting, which technical requirements are missing, and which bullet points deserve focus. CareerMatch AI automates that comparison using deterministic Python skill matching for reproducible scoring and Google Gemini for concise, evidence-grounded recommendations.

---

## Key Features Implemented

- **PDF Resume Upload & Validation:** Client-side and server-side validation for `.pdf` files up to 5 MB, MIME type check, `%PDF-` magic-header check, basename filename sanitization (max 255 characters), and in-memory text extraction via PyMuPDF (rejects empty, password-protected, corrupted, and image-only/scanned PDFs).
- **Deterministic Skill Matching & Scoring:** Canonical technical skill dictionary with alias normalization and token-boundary regexes separates required vs. preferred skills, keeps soft skills out of technical scoring, and computes an explainable integer score (0–100) in Python—weighted 70% required / 30% preferred (redistributed to 100% if only one category is present).
- **AI-Powered Qualitative Insights:** Sends Python-verified matched/missing skill lists along with untrusted resume/JD text (wrapped in XML delimiters) to Google Gemini with `temperature=0.0` and a strict Pydantic JSON schema. Gemini cannot modify scores or skill counts.
- **Interactive Results Report:** Displays compatibility gauge, coverage bar chart (Recharts), overall summary, top 3 improvement priorities, matching skills with evidence, missing required/preferred skills, keyword coverage, resume strengths, and actionable recommendations.
- **Supabase Authentication:** Email/password signup and login (handles both immediate sessions and email confirmation flows), friendly rate-limit (HTTP 429) messages, proactive JWT refresh, and protected routes (`/dashboard`, `/results`, `/results/:analysisId`, `/history`).
- **Private Analysis History:** Full CRUD persistence (`GET /api/history`, `GET /api/history/{analysis_id}`, `DELETE /api/history/{analysis_id}`) scoped strictly to the authenticated user, with client-side search filtering, delete confirmation modal, and user-scoped in-memory report state cleared on logout, account switch, or deletion.
- **Health & Readiness Probes:** Public `GET /api/health` (service and configuration flags) and `GET /api/health/db` (executes `SELECT 1` with sanitized error output).

---

## Technology Stack

- **Frontend:** React 19, Vite 8, Tailwind CSS 4, React Router 7, Recharts, Lucide React, `@supabase/supabase-js`
- **Backend:** Python, FastAPI, Pydantic / `pydantic-settings`, PyMuPDF (`fitz`), PyJWT (`PyJWT[crypto]`), SQLAlchemy 2, `psycopg2-binary`, `google-genai`, Uvicorn
- **Authentication & Database:** Supabase Auth (JWKS asymmetric JWT verification + optional legacy HS256), Supabase PostgreSQL (production), SQLite (local development)
- **AI:** Google Gemini API (`gemini-2.5-flash` default, backend-only)
- **Hosting:** Vercel (frontend), Render (backend), Supabase (auth & PostgreSQL)

---

## Architecture Overview

```text
React + Vite + Tailwind (Vercel)
  ├── Authenticates directly with Supabase Auth (public anon key only)
  └── Calls FastAPI backend with Authorization: Bearer <access_token>
          │
          ▼
FastAPI Backend (Render)
  ├── Verifies Supabase JWT via JWKS (or optional legacy HS256)
  ├── Validates inputs & extracts PDF text in memory (PyMuPDF)
  ├── Computes deterministic skill matches & score (Python)
  ├── Requests qualitative JSON insights (Google Gemini API)
  └── Persists & queries analyses scoped by verified user_id (SQLAlchemy)
          │
          ▼
Supabase PostgreSQL (RLS enabled, zero browser policies)
```

For detailed component responsibilities, request flows, JWT verification, scoring rules, and Mermaid diagrams, see [docs/architecture.md](docs/architecture.md).

---

## Authentication and Data Flow

1. Users sign up or log in on the frontend via Supabase Auth (`VITE_SUPABASE_URL` + public `VITE_SUPABASE_ANON_KEY`).
2. Protected API calls attach the user's Supabase JWT access token in the `Authorization: Bearer <token>` header. The frontend API client (`frontend/src/services/api.js`) proactively refreshes tokens expiring within 15 seconds and retries once on HTTP `401` before signing out.
3. The FastAPI dependency (`backend/app/core/auth.py`) validates the JWT signature against `{SUPABASE_URL}/auth/v1/.well-known/jwks.json` (for `ES256`, `RS256`, `EdDSA`), or via `SUPABASE_JWT_SECRET` for legacy `HS256` tokens only when explicitly configured. Required claims: `exp`, `sub`, `aud`, and `iss`, with `leeway=10` seconds for minor clock skew.
4. All history reads, single-report lookups, and deletes filter strictly by `AnalysisRecord.user_id == current_user.id`. Requesting or deleting another user's record returns `404` without leaking its existence.
5. Client-side `latestAnalysis` state is isolated inside a route tree keyed by `user?.id || 'anon'` so logging out or switching accounts immediately clears the previous user's in-memory report.

---

## Project Structure

```text
careermatch-ai/
├── backend/
│   ├── app/
│   │   ├── api/routes.py          # REST API endpoints (/api/*)
│   │   ├── core/auth.py           # Supabase JWT verification dependency
│   │   ├── core/config.py         # Pydantic settings & validation limits
│   │   ├── db/database.py         # SQLAlchemy engine, SSL/pool config, readiness probe
│   │   ├── models/                # Pydantic schemas & ORM AnalysisRecord model
│   │   ├── services/              # PDF extraction, skill matcher, scoring, Gemini, history
│   │   └── main.py                # FastAPI app, CORS, lifespan, exception handlers
│   ├── scripts/
│   │   └── test_postgres_connection.py
│   ├── tests/                     # Pytest suite (API, auth, DB safeguards, history, scoring)
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/            # Analysis inputs, ProtectedRoute, layout, UI primitives
│   │   ├── context/               # AuthContext and useAuth hook
│   │   ├── lib/supabase.js        # Browser Supabase client (anon key only)
│   │   ├── pages/                 # Landing, Login, Signup, Dashboard, Results, History
│   │   ├── services/api.js        # Fetch wrapper with URL normalization & JWT refresh
│   │   └── utils/latestAnalysis.js
│   ├── tests/                     # Node built-in test runner suite
│   ├── vercel.json                # SPA rewrite rule for Vercel
│   └── package.json
├── docs/
│   ├── architecture.md
│   ├── supabase_schema.sql        # Idempotent PostgreSQL schema + RLS setup
│   └── supabase_setup.md
└── README.md
```

---

## Local Setup

### Prerequisites

- **Python** 3.x (virtual environment uses Python 3.13 locally; no repo-level version pin file is present)
- **Node.js** & **npm** (required for Vite and `node --test`)
- A **Google Gemini API key** (for live `/api/analyze` calls)
- A **Supabase project** (for authentication; SQLite works locally without PostgreSQL)

### 1. Backend Setup

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment:

- **Windows (PowerShell):** `.venv\Scripts\Activate.ps1`
- **macOS / Linux:** `source .venv/bin/activate`

Install dependencies:

```bash
pip install -r requirements.txt
```

Create `backend/.env` from `backend/.env.example` and configure the following variable names (never commit `.env`):

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `APP_NAME` | No | `CareerMatch AI API` | FastAPI application title |
| `APP_ENV` | No | `development` | Environment label |
| `FRONTEND_ORIGIN` | No | `http://localhost:5173` | Allowed CORS origin(s), comma-separated |
| `GEMINI_API_KEY` | For `/api/analyze` | *(empty)* | Google Gemini API key (backend-only) |
| `GEMINI_MODEL` | No | `gemini-2.5-flash` | Gemini model ID |
| `GEMINI_TIMEOUT_SECONDS` | No | `45` | Timeout for Gemini API calls (in code defaults) |
| `DATABASE_URL` | No | `sqlite:///./careermatch.db` | SQLite locally; Supabase PostgreSQL URI in prod |
| `AUTO_INIT_DB` | No | `true` | Auto-create tables on startup (`false` recommended in prod) |
| `DB_POOL_SIZE` | No | `5` | SQLAlchemy PostgreSQL pool size |
| `DB_MAX_OVERFLOW` | No | `5` | SQLAlchemy PostgreSQL max overflow connections |
| `SUPABASE_URL` | For auth | *(empty)* | Supabase project URL for JWT issuer & JWKS |
| `SUPABASE_JWT_SECRET` | Optional | *(empty)* | Only needed for legacy `HS256` JWT signing |
| `SUPABASE_JWT_AUDIENCE` | No | `authenticated` | Expected JWT `aud` claim (in code defaults) |

Start the backend server (from `backend/`):

```bash
uvicorn app.main:app --reload --port 8000
```

Interactive OpenAPI docs are available at `http://localhost:8000/docs`.

### 2. Frontend Setup

```bash
cd frontend
npm install
```

Create `frontend/.env` from `frontend/.env.example` and configure the following variable names (never place secret keys or Supabase `service_role` keys here):

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `VITE_API_BASE_URL` | No | `http://localhost:8000/api` | FastAPI base URL (auto-normalized to end with `/api`) |
| `VITE_SUPABASE_URL` | Yes (for auth) | *(empty)* | Supabase project URL |
| `VITE_SUPABASE_ANON_KEY` | Yes (for auth) | *(empty)* | Public Supabase anon key |

Start the frontend development server (from `frontend/`):

```bash
npm run dev
```

Open the local URL printed by Vite (typically `http://localhost:5173`).

---

## Testing & Linting

### Backend (pytest)

Tests run against an isolated temporary SQLite database per test and mock Gemini calls and JWKS keys, so local dev data and live APIs are untouched.

```bash
cd backend
pytest -v
```

### Frontend (Node Test Runner & Oxlint)

```bash
cd frontend
npm test
npm run lint
npm run build
```

---

## API Endpoints

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| `GET` | `/` | Public | Basic root status response |
| `GET` | `/api/health` | Public | Health check and config readiness flags |
| `GET` | `/api/health/db` | Public | Database `SELECT 1` readiness probe |
| `POST` | `/api/analyze/preview` | Bearer JWT | Validates inputs and extracts PDF text (no AI/DB write) |
| `POST` | `/api/analyze` | Bearer JWT | Full PDF extraction, scoring, Gemini analysis, and save |
| `GET` | `/api/history` | Bearer JWT | Lists authenticated user's saved analyses (newest first) |
| `GET` | `/api/history/{analysis_id}` | Bearer JWT | Fetches one full saved report owned by the user |
| `DELETE` | `/api/history/{analysis_id}` | Bearer JWT | Deletes one saved report owned by the user |

---

## Deployment Overview

1. **Supabase (Auth + PostgreSQL):**
   - Run [docs/supabase_schema.sql](docs/supabase_schema.sql) in the Supabase SQL Editor to create `public.analyses`, indexes, and enable RLS with no browser policies.
   - Follow [docs/supabase_setup.md](docs/supabase_setup.md) to copy the IPv4-compatible **Session Pooler** URI (port `5432`) with `?sslmode=require`.
2. **Backend (Render):**
   - Set environment variables in the Render dashboard (`FRONTEND_ORIGIN`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `DATABASE_URL`, `SUPABASE_URL`, `AUTO_INIT_DB=false`, and optional pool/HS256 settings).
   - Start with Uvicorn pointing at `app.main:app` from `backend/` (note: no `render.yaml` or `.python-version` file is stored in this repository; service build/start settings live in the Render dashboard).
   - Optional connectivity check before deployment: run `backend/scripts/test_postgres_connection.py` with `TEST_DATABASE_URL` set in your shell.
3. **Frontend (Vercel):**
   - Root directory: `frontend/`.
   - Set `VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, and `VITE_SUPABASE_ANON_KEY` in Vercel environment variables.
   - [frontend/vercel.json](frontend/vercel.json) configures the catch-all SPA rewrite so refreshing routes like `/dashboard`, `/history`, and `/results/:analysisId` serves `index.html`.

---

## Privacy & Security Notes

- **No PDF or resume text storage:** Uploaded PDFs are processed strictly in memory with PyMuPDF and discarded immediately. Neither PDF bytes nor extracted resume text are saved to the database.
- **What is stored:** Only structured analysis metadata and results (`job_role`, sanitized `resume_filename`, character counts, `job_description`, deterministic scores/skill lists, Gemini qualitative feedback, `model_used`, `created_at`, and `user_id`).
- **Backend-only secrets:** `GEMINI_API_KEY`, `DATABASE_URL`, and optional `SUPABASE_JWT_SECRET` exist exclusively on the backend. The frontend only uses the public `VITE_SUPABASE_ANON_KEY`.
- **Database & API isolation:** Supabase RLS is enabled on `public.analyses` with intentionally zero `anon`/`authenticated` policies, blocking direct browser PostgREST access. Every protected FastAPI query filters by the `sub` claim from a cryptographically verified Supabase JWT.
- **Input & error hygiene:** Inputs are validated before PDF parsing, AI calls, or database writes (`job_role` ≤ 255 chars, sanitized basename `resume_filename` ≤ 255 chars, `job_description` 50–20,000 chars, PDF ≤ 5 MB). Unexpected server errors are logged server-side via `logger.exception` while clients receive only a generic `500` message without stack traces or internal details.
- **Prompt-injection mitigation:** Resume and job description text are wrapped in XML delimiters (`<resume_text>`, `<job_description_text>`) and treated strictly as untrusted data by the Gemini system instruction.

---

## Limitations & Potential Future Improvements

**Current limitations (by design):**
- Only text-based PDF resumes are supported (no OCR for scanned/image-only PDFs, and no DOCX parsing).
- Skill matching relies on an extensible, curated dictionary of canonical technical skills and aliases (`backend/app/services/skill_matcher.py`).
- `GET /api/history` returns all saved rows for a user without pagination.
- Soft skills are extracted and passed to Gemini as context, but they are not surfaced as a dedicated breakdown in the API response or UI.
- Saved `job_description` text is returned by `GET /api/history/{analysis_id}` but is not currently rendered on `ResultsPage`.
- No automated frontend component/E2E tests or CI workflow are configured in the repository.

**Potential future improvements (not implemented):**
- History pagination and server-side filtering.
- Option to view the saved job description directly on the results report.
- Password reset flow and show/hide password toggle on auth pages.
- Code splitting to reduce the main Vite JS bundle chunk size.
- Automated CI pipeline and Render IaC (`render.yaml` / `.python-version`).
