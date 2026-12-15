-- CareerMatch AI — Production PostgreSQL Schema for Supabase
-- Run this idempotent script in the Supabase SQL Editor before deploying FastAPI.
-- Uploaded PDFs and full extracted resume text are intentionally NOT stored.

CREATE TABLE IF NOT EXISTS public.analyses (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL,
    job_role VARCHAR(255) NOT NULL,
    resume_filename VARCHAR(255) NOT NULL,
    resume_char_count INTEGER NOT NULL,
    job_description TEXT NOT NULL,
    job_description_char_count INTEGER NOT NULL,
    compatibility_score INTEGER NOT NULL,
    required_matched_count INTEGER NOT NULL,
    required_total_count INTEGER NOT NULL,
    required_coverage_percentage INTEGER NOT NULL,
    required_weight_applied INTEGER NOT NULL,
    preferred_matched_count INTEGER NOT NULL,
    preferred_total_count INTEGER NOT NULL,
    preferred_coverage_percentage INTEGER NOT NULL,
    preferred_weight_applied INTEGER NOT NULL,
    matching_skills JSON NOT NULL,
    missing_skills JSON NOT NULL,
    keyword_analysis JSON NOT NULL,
    resume_strengths JSON NOT NULL,
    improvement_recommendations JSON NOT NULL,
    overall_summary TEXT NOT NULL,
    top_three_priorities JSON NOT NULL,
    model_used VARCHAR(100) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_analyses_user_id ON public.analyses (user_id);
CREATE INDEX IF NOT EXISTS ix_analyses_created_at ON public.analyses (created_at);

-- Lock down direct PostgREST access from browser clients using the public anon key.
-- Deliberately NO anon or authenticated RLS policies are created here; FastAPI
-- handles all queries server-side and enforces user_id ownership from verified JWTs.
ALTER TABLE public.analyses ENABLE ROW LEVEL SECURITY;
