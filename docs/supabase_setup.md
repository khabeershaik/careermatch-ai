# Supabase PostgreSQL Setup Guide (CareerMatch AI)

This guide explains how to prepare your Supabase PostgreSQL database safely before deploying the backend. Keep your local `backend/.env` pointing to SQLite during normal local development.

---

## 1. Initialize the `analyses` Table and Enable RLS

1. Open your project in the **Supabase Dashboard**.
2. Go to **SQL Editor** -> **New query**.
3. Copy and run the entire contents of [supabase_schema.sql](supabase_schema.sql).
4. Verify in **Database -> Tables** that `public.analyses` exists with **RLS Enabled** (and **0 policies**).
   - Keeping RLS enabled with no `anon` or `authenticated` policies prevents anyone from reading or writing `analyses` directly from the browser using your public `VITE_SUPABASE_ANON_KEY`.
   - Your FastAPI backend connects server-side via `DATABASE_URL` and enforces `user_id` ownership after verifying each user's Supabase JWT.

---

## 2. Copy the Session Pooler Connection String

Render and many IPv4-only environments cannot connect to Supabase's direct IPv6 host (`db.<project-ref>.supabase.co`). Use the **Session Pooler** instead:

1. In Supabase Dashboard, click **Connect** (top bar) or go to **Project Settings -> Database**.
2. Under **Connection string**, select **Method: Session pooler** (port `5432`, NOT Transaction pooler `6543`).
3. Copy the URI, replace `[YOUR-PASSWORD]` with your database password, and ensure `?sslmode=require` is included:
   ```text
   postgresql://postgres.<project-ref>:<your-db-password>@aws-0-<region>.pooler.supabase.com:5432/postgres?sslmode=require
   ```
4. Save this value **only** in your production backend environment (e.g., Render Environment Variables as `DATABASE_URL`) — never commit it to Git or put it in frontend `.env` files.

---

## 3. Keep Local Development Safe

- Leave `DATABASE_URL=sqlite:///./careermatch.db` in your local `backend/.env` so local tests and experiments do not alter production data.
- `backend/careermatch.db` and any `.db` backups remain local and gitignored.
