# Deployment Guide — CreatorPulse AI

Deploy = **Render** (FastAPI backend) + **Vercel** (React frontend). ~15 minutes.

---

## 1. Push the code to GitHub

The repo already has a remote. From the project folder:

```bash
git add -A
git commit -m "deploy prep"
git push origin main
```

(Or push your current branch — Render/Vercel can deploy any branch.)

---

## 2. Backend on Render

1. Go to https://render.com → **New → Blueprint** → connect your GitHub repo.
   Render reads `render.yaml` and creates the `creatorpulse-ai-backend` service
   automatically (Python 3.12, `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`,
   health check `/api/health`).
2. Open the service → **Environment** tab. Fill in every `sync: false` variable:

| Variable | Value comes from |
|----------|------------------|
| `LLM_PROVIDER` | `auto` |
| `LLM_MODEL` | `openai/gpt-oss-120b` (or leave unset) |
| `GROQ_API_KEY` | https://console.groq.com → API Keys (`gsk_...`) |
| `GEMINI_API_KEY` | https://aistudio.google.com/app/apikey (fallback) |
| `POLLINATIONS_TOKEN` | https://pollinations.ai → account/token (free, raises image limits) |
| `HUGGINGFACE_API_KEY` | https://huggingface.co/settings/tokens (free, image fallback) |
| `TAVILY_API_KEY` | https://tavily.com (optional — live trend research) |
| `YOUTUBE_API_KEY` | Google Cloud → YouTube Data API v3 (optional) |
| `SUPABASE_URL` | https://supabase.com → Project Settings → API (optional but recommended) |
| `SUPABASE_SERVICE_ROLE_KEY` | same page — **server-side only, never expose to frontend** |
| `CORS_ORIGINS` | step 4 below — set to your Vercel URL when known |
| `RATE_LIMIT_RPM` | `20` (already set in render.yaml) |

3. **Deploy**. Wait for the build (~3-5 min). When live, open
   `https://<your-app>.onrender.com/api/health` — expect `{"status":"healthy"}`.
   First load may take ~30-60s (free tier cold start — normal).

---

## 3. Frontend on Vercel

1. https://vercel.com → **Add New → Project** → import the same repo.
2. **Root Directory**: set to `frontend` (Framework preset: Vite — auto-detected).
3. **Environment Variables**: add
   `VITE_API_URL` = `https://<your-app>.onrender.com` (your Render URL, no trailing slash).
4. **Deploy**. You get `https://<project>.vercel.app`.

(Netlify alternative: same repo, base directory `frontend`, build `npm run build`,
publish `frontend/dist`, env var `VITE_API_URL` identical.)

---

## 4. Lock down CORS

Back in **Render → Environment**, set:

```
CORS_ORIGINS=https://<your-project>.vercel.app
```

(Swap in your real Vercel domain; add `,http://localhost:5173` if you also
want local dev to keep working.) → **Save** → Render redeploys automatically.

---

## 5. Post-deploy smoke test

- [ ] `https://<app>.onrender.com/api/health` → `{"status":"healthy"}`
- [ ] Open the Vercel URL — Dashboard, Trends, AI Studio, Thumbnails,
      Image Studio, Creator Toolkit, Quick Templates, Content Library,
      Calendar & Drafts, Insights, Settings all load.
- [ ] Creator Toolkit → run all 4 tools (Repurpose, Hooks, Captions, SEO) —
      outputs should NOT show the "Mock fallback" badge (means Groq key works).
- [ ] Thumbnail Studio → generate 1 thumbnail; Image Studio → 1 image.
      Real images or clearly-labeled placeholders are both acceptable;
      broken images are not.
- [ ] Save a draft → Calendar & Drafts → drag it to a date → reload → persists.

---

## 6. Supabase persistence (recommended)

Without Supabase, drafts/calendar live in `backend/data/*.json` on Render's
ephemeral disk — **they reset on every redeploy/restart**.

1. https://supabase.com → New project (free tier).
2. **SQL Editor** → run:

```sql
create table if not exists public.drafts (
  id uuid primary key default gen_random_uuid(),
  platform text not null,
  title text not null,
  status text not null default 'idea',
  scheduled_date date,
  tags text[] default '{}',
  language text default 'English',
  hook text,
  content_payload jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
```

3. Project Settings → API → copy `Project URL` → `SUPABASE_URL`, and
   `service_role` key → `SUPABASE_SERVICE_ROLE_KEY` into Render env vars → redeploy.
   The drafts router switches to Supabase automatically; JSON fallback remains
   for local dev.

---

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| CORS error in browser console | `CORS_ORIGINS` missing/wrong domain | Set it to your exact Vercel URL in Render env, redeploy |
| 502 / site won't load | Render free tier cold start (~30-60s) | Wait and retry; the frontend auto-retries once and shows a "waking up" message |
| "Mock fallback" badge on Toolkit | `GROQ_API_KEY`/`GEMINI_API_KEY` unset or invalid | Check keys in Render env; verify at console.groq.com |
| Image placeholders everywhere | Pollinations anonymous quota exhausted | Add `POLLINATIONS_TOKEN` and/or `HUGGINGFACE_API_KEY` |
| Drafts disappear after redeploy | No Supabase configured | Follow section 6 |
| `model_not_found`-style LLM errors | Retired model name | `LLM_MODEL` is honored; Groq/Gemini auto-fallback lists are built in |
| Vercel build fails | Wrong root directory | Set Root Directory = `frontend` |
