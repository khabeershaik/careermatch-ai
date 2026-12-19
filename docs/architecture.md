# CareerMatch AI — Architecture Overview

This document describes the current implemented architecture of **CareerMatch AI** across the React frontend, FastAPI backend, Supabase Auth/PostgreSQL, and Google Gemini API.

---

## 1. System Architecture

```mermaid
flowchart LR
    User["Browser User"] --> Vercel["Frontend SPA\nReact + Vite + Tailwind\n(Vercel)"]
    Vercel -->|"Signup / Login / Refresh\n(public anon key)"| SupaAuth["Supabase Auth\n(JWT Issuer & JWKS)"]
    Vercel -->|"HTTPS + Bearer JWT"| API["Backend API\nFastAPI + Uvicorn\n(Render)"]
    API -->|"JWKS Fetch (cached)"| SupaAuth
    API -->|"Qualitative Analysis\n(structured JSON)"| Gemini["Google Gemini API"]
    API -->|"SQLAlchemy ORM\n(SSL Session Pooler)"| PG["Supabase PostgreSQL\npublic.analyses\n(RLS enabled, 0 policies)"]
```

### Component Responsibilities

| Layer | Location | Responsibility |
| --- | --- | --- |
| **Frontend UI** | `frontend/src/pages/`, `frontend/src/components/` | Landing, auth screens, PDF upload dropzone, job description form, Recharts results dashboard, and history table with delete confirmation. |
| **Auth Context & Routing** | `frontend/src/context/AuthContext.jsx`, `frontend/src/App.jsx`, `frontend/src/components/auth/ProtectedRoute.jsx` | Manages Supabase session state, guards private routes, translates 429 auth rate-limit messages, and isolates `latestAnalysis` state per authenticated user ID via keyed `UserScopedRoutes`. |
| **Frontend API Client** | `frontend/src/services/api.js` | Normalizes `VITE_API_BASE_URL` to end with `/api`, attaches Bearer JWTs, proactively refreshes expiring tokens (within 15s), retries once on `401`, and maps HTTP errors cleanly. |
| **FastAPI Entry & Middleware** | `backend/app/main.py`, `backend/app/core/config.py` | Configures CORS from `FRONTEND_ORIGIN`, runs optional `init_db()` on startup lifespan, formats `RequestValidationError` responses, and logs unexpected exceptions while returning generic `500` responses. |
| **JWT Verification** | `backend/app/core/auth.py` | Validates incoming Supabase Bearer tokens via JWKS (primary) or optional legacy `HS256` secret and yields `AuthenticatedUser(id, email, role)`. |
| **PDF Processing** | `backend/app/services/pdf_service.py` | Sanitizes filenames, enforces PDF type/size/magic-header checks, and extracts text strictly in memory using PyMuPDF (`fitz`). |
| **Deterministic Matching & Scoring** | `backend/app/services/skill_matcher.py`, `backend/app/services/scoring_service.py` | Splits JD required vs. preferred sections, matches canonical technical skills via token-boundary regexes, calculates weighted integer scores (0–100), and enforces verified outputs. |
| **AI Qualitative Analysis** | `backend/app/services/gemini_service.py` | Wraps untrusted resume/JD text in XML delimiters, passes Python-verified skill results to Gemini (`temperature=0.0`, strict schema), and sanitizes SDK/network errors. |
| **Persistence Service** | `backend/app/services/history_service.py`, `backend/app/db/database.py`, `backend/app/models/db_analysis.py` | Handles SQLite (local) and PostgreSQL/Supabase (prod) connections with SSL & pooling, plus user-scoped CRUD on `analyses`. |

---

## 2. Frontend-to-Backend Request Flow

```mermaid
sequenceDiagram
    actor U as User
    participant FE as React App (api.js)
    participant SA as Supabase Auth
    participant BE as FastAPI (/api/analyze)
    participant PDF as PyMuPDF (in-memory)
    participant SM as Skill Matcher & Scorer
    participant GM as Gemini API
    participant DB as PostgreSQL (analyses)

    U->>FE: Upload PDF + JD + optional role
    FE->>SA: getSession() (refresh if expiring <= 15s)
    SA-->>FE: Access JWT
    FE->>BE: POST /api/analyze (multipart + Bearer JWT)
    BE->>SA: Verify JWT via cached JWKS
    BE->>BE: Validate JD (50-20,000 chars) & role (<= 255 chars)
    BE->>PDF: Sanitize filename, validate PDF, extract text
    BE->>SM: Match required/preferred technical skills & score
    BE->>GM: Request GeminiQualitativeOutput (temperature=0.0)
    GM-->>BE: Structured JSON qualitative insights
    BE->>SM: build_verified_analysis (lock counts & matches)
    BE->>DB: INSERT AnalysisRecord (user_id = JWT sub)
    DB-->>BE: Saved record (id, created_at)
    BE-->>FE: 200 AnalyzeResponse
    FE-->>U: Navigate to /results/:id
```

On HTTP `401`, `requestJson` attempts `refreshSession()` once and replays the request. If it still returns `401`, the frontend calls `signOut()` and surfaces an error message. On HTTP `429`, the rate-limit detail is returned without signing the user out.

---

## 3. Supabase JWT Verification

Implemented in `backend/app/core/auth.py` via FastAPI's `HTTPBearer(auto_error=False)`:

- **Primary (Asymmetric JWKS):** For `ES256`, `RS256`, and `EdDSA` tokens, fetches signing keys using a cached `jwt.PyJWKClient` (`cache_keys=True`, `cache_jwk_set=True`, `lifespan=300`, `timeout=10`) pointing to `{SUPABASE_URL}/auth/v1/.well-known/jwks.json`.
- **Legacy HS256 (Opt-In):** Accepted **only** when `SUPABASE_JWT_SECRET` is explicitly configured to a non-placeholder value in backend settings.
- **Claims & Clock Skew:** Requires `exp`, `sub`, `aud` (default `"authenticated"`), and `iss` (`{SUPABASE_URL}/auth/v1`). Rejects empty `sub` values. Applies `leeway=10` seconds to tolerate minor clock skew between Supabase and Render.
- **Error Responses:**
  - Missing header, non-Bearer scheme, unsupported algorithm, bad signature, wrong `iss`/`aud`, empty `sub`, or expired token → HTTP `401` with `WWW-Authenticate: Bearer`.
  - Unconfigured `SUPABASE_URL` or JWKS connection failure → HTTP `503`.

---

## 4. Resume PDF Processing Flow

Handled strictly in memory by `backend/app/services/pdf_service.py` (no uploaded file is ever written to disk):

1. **Filename sanitization:** `sanitize_pdf_filename` trims whitespace, normalizes `\` to `/`, and keeps only the final basename segment.
2. **Pre-read checks:** Rejects empty filenames (`400`), non-`.pdf` extensions (`400`), basenames exceeding `255` characters (`422`), and disallowed MIME types (`400`; allows `application/pdf`, `application/x-pdf`, and `application/octet-stream`).
3. **Bounded read:** Reads at most `max_pdf_size_bytes + 1` bytes (5 MB limit), rejecting empty files (`400`) and oversized payloads (`413`).
4. **Magic header check:** Verifies leading bytes start with `%PDF-` (`400`).
5. **Text extraction:** Opens the stream with `fitz.open(stream=file_bytes, filetype="pdf")`, rejects password-protected (`400`) or corrupted (`400`) files, joins non-empty page texts, and rejects image-only/scanned PDFs with no extractable text (`422`).

---

## 5. Gemini Integration & Deterministic Scoring

CareerMatch AI strictly separates **numerical scoring** (Python) from **qualitative writing** (Gemini):

1. **JD Section Splitting (`skill_matcher.py`):** Splits job descriptions into required and preferred text using section headers (`Required`, `Must Have`, `Qualifications`, `Preferred`, `Nice to Have`, `Bonus`, etc.) and sentence hints (`is a plus`, `is preferred`, etc.).
2. **Skill Extraction:** Matches against `TECHNICAL_SKILL_DEFINITIONS` using token-boundary regexes compiled to avoid substring false positives (e.g., `java` will not match `javascript`, `sql` will not match `postgresql`, `.js` inside `Node.js` will not match `js`, and `"Go to"` will not match `Go`). Soft skills (`SOFT_SKILL_DEFINITIONS`) are tracked separately and excluded from technical scoring.
3. **Compatibility Scoring (`scoring_service.py`):**
   - `required_skills`: **70%** weight; `preferred_skills`: **30%** weight.
   - If only one category is present in the JD, that category receives **100%** weight. If neither is present, the score is `0`.
   - Deduplicates case-insensitively, removes overlap between matched and missing lists, and returns a clamped integer (`0–100`).
4. **Gemini Qualitative Request (`gemini_service.py`):**
   - Runs synchronously inside `asyncio.to_thread` with `GEMINI_TIMEOUT_SECONDS` (default 45s) and `temperature=0.0`.
   - System instructions enforce grounding and prompt-injection defense; untrusted inputs are delimited in `<verified_skill_analysis>`, `<job_description_text>`, and `<resume_text>`.
   - Requests structured JSON matching `GeminiQualitativeOutput` (no defaults, compatible with `google-genai` schema conversion).
5. **Deterministic Verification (`build_verified_analysis`):**
   - Constructs `matching_skills` strictly from Python's `all_matched_technical` list (attaching Gemini's evidence text where provided, with a neutral fallback).
   - Filters any missing skill out of `resume_strengths.technical_skills`.
   - Preserves Python-computed `required_skills_*`, `preferred_skills_*`, and `keyword_analysis` lists/percentages unchanged.
   - Deduplicates and caps `top_three_priorities` at 3 entries.

---

## 6. Database Persistence & History CRUD

Schema defined in both `backend/app/models/db_analysis.py` and `docs/supabase_schema.sql`:

- **Single table:** `public.analyses`
- **Indexed columns:** `user_id` (`ix_analyses_user_id`), `created_at` (`ix_analyses_created_at`)
- **Primary key:** `id` (`VARCHAR(36)` UUID string)
- **Stored columns:** metadata (`user_id`, `job_role`, `resume_filename`, `resume_char_count`, `job_description`, `job_description_char_count`, `model_used`, `created_at`), scalar scoring breakdown integers, `overall_summary`, and JSON payloads (`matching_skills`, `missing_skills`, `keyword_analysis`, `resume_strengths`, `improvement_recommendations`, `top_three_priorities`).
- **Intentionally NOT stored:** uploaded PDF binary content and full extracted resume text.
- **Engine safeguards (`backend/app/db/database.py`):**
  - Normalizes `postgres://` URLs to `postgresql://`.
  - Anchors relative SQLite paths (`sqlite:///./...`) inside `backend/`.
  - Enforces `sslmode=require` on PostgreSQL connections when absent.
  - Configures `pool_pre_ping=True`, `pool_recycle=300`, `DB_POOL_SIZE` (default `5`), and `DB_MAX_OVERFLOW` (default `5`).
  - Honors `AUTO_INIT_DB` (skip `create_all` in production when set to `false`).
  - `GET /api/health/db` executes `SELECT 1` and returns dialect/connection status without echoing credentials or URLs.

**CRUD Endpoints (`history_service.py`):**
- `save_analysis`: inserts row scoped to `current_user.id`.
- `list_analyses`: selects rows where `user_id == current_user.id`, ordered by `created_at DESC`.
- `get_analysis_detail`: selects single row matching both `id` and `user_id`; returns `None` → HTTP `404`.
- `delete_analysis`: deletes single row matching both `id` and `user_id`; returns `False` → HTTP `404`.

---

## 7. User Isolation & Security Boundaries

- **Row Level Security:** `ALTER TABLE public.analyses ENABLE ROW LEVEL SECURITY;` is enabled in `docs/supabase_schema.sql` with **zero** `anon` or `authenticated` policies. Direct browser queries via Supabase PostgREST are denied.
- **Server-side ownership:** All protected endpoints derive `user_id` strictly from the verified JWT `sub` claim—any client-supplied `user_id` form field is ignored.
- **Non-enumerable errors:** Accessing or deleting another user's `analysis_id` returns HTTP `404`, identical to a nonexistent ID.
- **Frontend state isolation:** `App.jsx` mounts `<UserScopedRoutes key={currentUserId || 'anon'} userId={currentUserId} />`, immediately unmounting and discarding the previous user's `latestAnalysis` state on logout or user switch. Helper functions (`frontend/src/utils/latestAnalysis.js`) double-check `userId` equality and clear state when the active report is deleted. `DashboardPage` guards in-flight submissions with `isMountedRef`.
- **Secret isolation:** `GEMINI_API_KEY`, `DATABASE_URL`, and optional `SUPABASE_JWT_SECRET` live only on the backend. The frontend bundle only receives `VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, and the public `VITE_SUPABASE_ANON_KEY`.

---

## 8. Error Handling, Validation & Logging

- **Early request validation (`routes.py`, `pdf_service.py`, `config.py`):**
  - `job_description`: trimmed, 50–20,000 characters (`422`).
  - `job_role`: trimmed, max 255 characters (`422`), defaults to `"Unspecified Role"` when blank.
  - `resume_filename`: sanitized to basename, max 255 characters (`422`).
  - Both text validations execute before PDF parsing, Gemini requests, or database writes.
- **Global exception handlers (`main.py`):**
  - `RequestValidationError` returns concise HTTP `422` `{"detail": "..."}` messages.
  - `Exception` handler logs the full traceback via `logger.exception("Unhandled server error.")` and returns a sanitized HTTP `500` `{"detail": "An unexpected server error occurred. Please try again."}`.
- **Gemini error translation (`gemini_service.py`):**
  - Missing key → `503`
  - API `429` → `429`
  - API `401`/`403`/`404`/other → `502`
  - API `408`/`504`/`TimeoutError` → `504`
  - Invalid JSON / Pydantic `ValidationError` → `502`
  - SDK error messages containing keys or raw payloads are never forwarded to clients.
- **Logging:** Standard Python module loggers (`logging.getLogger(__name__)`) are used in `main.py`, `routes.py`, `auth.py`, `database.py`, and `gemini_service.py`.

---

## 9. Deployment Architecture

```mermaid
flowchart TB
    subgraph Client
        B["Web Browser"]
    end
    subgraph Vercel["Vercel (Frontend)"]
        SPA["Static Vite Build\nfrontend/vercel.json SPA rewrite"]
    end
    subgraph Render["Render (Backend)"]
        U["Uvicorn / FastAPI\nbackend/app/main.py"]
    end
    subgraph Supabase["Supabase"]
        Auth["Supabase Auth\n(JWKS + Sessions)"]
        DB["PostgreSQL\nSession Pooler :5432\n(sslmode=require)"]
    end
    subgraph Google["Google AI"]
        Gem["Gemini API"]
    end

    B --> SPA
    B <--> Auth
    B -->|"CORS: FRONTEND_ORIGIN\nBearer JWT"| U
    U --> Auth
    U --> DB
    U --> Gem
```

- **Vercel:** Hosts the static React/Vite build from `frontend/`. `frontend/vercel.json` rewrites `/(.*)` to `/index.html` so direct loads and browser refreshes of client-side routes work properly.
- **Render:** Hosts the FastAPI backend using environment variables configured in the Render dashboard (`AUTO_INIT_DB=false` after schema initialization, Supabase Session Pooler port `5432` for IPv4 compatibility). No `render.yaml` or `.python-version` file is checked into this repository.
- **Supabase:** Provides authentication and managed PostgreSQL initialized from `docs/supabase_schema.sql`.
