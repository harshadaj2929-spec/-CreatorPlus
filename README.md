# CreatorPulse AI

> **CreatorPulse AI** is an agentic AI content studio for creators on YouTube,
> Instagram, X (Twitter), and LinkedIn. A multi-agent pipeline — Research →
> Strategy → Writer → Critic → SEO → Visual → Repurpose → Publish — takes your
> brief and produces a full content pack: scripts, SEO metadata, captions,
> verified image assets, a 7-day calendar, and multi-platform repurposing,
> all streamed live in the browser.

---

## Features

| Pillar | What it does |
|--------|--------------|
| **AI Studio** (`/studio`) | 8-agent pipeline streamed live via SSE; per-agent results, quality scores, JSON pack export |
| **Creator Toolkit** (`/toolkit`) | Repurposing Engine (1 script → reels/LinkedIn/X posts/hooks/captions/thumbnails), Viral Hooks, Captions & Hashtags, SEO & Title Optimizer — all structured-JSON LLM outputs with save-to-drafts |
| **AI Thumbnail Studio** (`/thumbnails`) | Prompt-based YouTube thumbnails, 8 style presets, 1–6 verified variations, per-image regenerate & download |
| **AI Image Studio** (`/images`) | Platform-correct images for YouTube, LinkedIn, Instagram (feed/story), X (post/square) |
| **Calendar & Drafts** (`/drafts`) | Kanban board, list, and month-calendar views; drag-and-drop scheduling; full CRUD; Supabase or local JSON storage |
| **Trend Explorer** | Real-time trends via Tavily + YouTube Data API (graceful fallback when unconfigured) |
| **Content Studio** (`/templates`) | Quick template-based content generation |
| **Comment Insights** | Comment sentiment & audience questions |
| **Brand Profile** | Tone, sample posts, brand colors — used by every agent |
| **Settings** | Provider status, theme, API key configuration hints |

### Agent pipeline

```
Brief (topic, platform, niche, language, brand voice)
  └─ Research Agent   → real trending data (Tavily + YouTube API + HN RSS)
  └─ Strategy Agent   → angles, hooks, 7-day calendar
  └─ Writer Agent     → scripts, captions, threads (EN / HI / MR)
  └─ Critic Agent     → scores each draft, loops max 2× until threshold passed
  └─ SEO Agent        → keywords, titles, meta description, hashtags, alt text
  └─ Visual Agent     → verified image files (Pollinations → HuggingFace)
  └─ Repurpose Agent  → Reels / LinkedIn / X / Shorts adaptations
  └─ Publish Agent    → pre-flight checklist, schedule, asset list, readiness
```

## Tech stack

- **Frontend**: React 19, Vite, Tailwind CSS v4, react-router, lucide-react
- **Backend**: FastAPI, Python 3.12+, Pydantic v2
- **LLM**: Groq (primary) → Google Gemini (fallback) → deterministic mock (dev)
- **Images**: Pollinations.ai (primary) → Hugging Face Inference (fallback)
- **Storage**: Supabase Postgres when configured, else local JSON files in `backend/data/`
- **Deploy**: Render (backend, `render.yaml`) + Vercel/Netlify (frontend)

## Setup

```bash
# Backend
python -m venv venv
venv/Scripts/activate          # Windows (venv/bin/activate on macOS/Linux)
pip install -r backend/requirements.txt
cp backend/.env.example backend/.env   # fill in keys
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload

# Frontend
cd frontend
npm install
npm run dev                    # http://localhost:5173 (proxies /api → :8000)
```

## Environment variables

| Variable | Required | Purpose |
|----------|----------|---------|
| `LLM_PROVIDER` | no | `auto` (default), `groq`, `gemini`, or `mock` (forces mock) |
| `GROQ_API_KEY` | recommended | Groq API key — primary LLM |
| `GEMINI_API_KEY` | optional | Gemini API key — LLM fallback |
| `LLM_MODEL` | no | Override default model (default `openai/gpt-oss-120b` on Groq) |
| `POLLINATIONS_TOKEN` | optional | Raises Pollinations.ai image rate limits |
| `HUGGINGFACE_API_KEY` | optional | Enables HF image fallback (FLUX.1-schnell, SDXL) |
| `TAVILY_API_KEY` | optional | Live web trend research |
| `YOUTUBE_API_KEY` | optional | YouTube trend data |
| `SUPABASE_URL` / `SUPABASE_SERVICE_ROLE_KEY` | optional | Persistent DB (drafts, brand profiles, projects, agent runs) |
| `CORS_ORIGINS` | optional | Comma-separated allowed origins |
| `RATE_LIMIT_RPM` | optional | Per-IP rate limit (default 20) |

With no LLM keys the app still works: toolkit/agents return deterministic mock
output (badged "Mock fallback" in the UI). Images still generate for real via
Pollinations.ai subject to its anonymous quota.

### Supabase table

Create a `drafts` table (SQL editor → new query):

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

Other tables (`brand_profiles`, `projects`, `content_items`, `agent_runs`)
follow the same pattern used by `backend/services/db.py`.

## Optional scripts

```bash
# Seed 5 demo drafts across the current month (not auto-run)
python -m backend.scripts.seed_drafts
```

## Deployment

**Render (backend)** — push repo to GitHub, New → Blueprint → select repo.
`render.yaml` provisions `creatorpulse-api` (uvicorn on `$PORT`) with
`SUPABASE_*`, `LLM_PROVIDER`, `GROQ_API_KEY`, `GEMINI_API_KEY`,
`TAVILY_API_KEY`, `YOUTUBE_API_KEY` as `sync: false` secrets to fill in the
dashboard. Note: `backend/data/` is ephemeral on Render — set Supabase vars
for persistence.

**Vercel/Netlify (frontend)** — import `frontend/` (or repo root with root
directory `frontend`). Set `VITE_API_URL` to the Render backend URL.
`frontend/vercel.json` already handles SPA rewrites.

## Project structure

```
backend/
  main.py               # FastAPI app, CORS, routers, rate limiting
  routers/              # agents, brand, comments, content, dashboard,
                        # drafts, images, settings, toolkit, trends
  services/
    agents/             # base Agent + 8 pipeline agents + SSE orchestrator
    llm.py              # Groq → Gemini → mock chain, structured JSON helpers
    image_gen.py        # verified image generation (download + validate)
    toolkit.py          # shared structured-call service for /api/toolkit
    data_access.py      # local JSON persistence
    db.py               # Supabase wrapper (graceful no-config fallback)
frontend/src/
  pages/                # Dashboard, AgentStudio, Toolkit, ThumbnailStudio,
                        # ImageStudio, CalendarDrafts, ContentStudio,
                        # TrendExplorer, CommentInsights, Settings
  components/           # Sidebar, TopBar, ui/* primitives
  api/apiClient.js      # fetch wrappers
  hooks/useAgentStream.js  # SSE consumer for the agent pipeline
```

## Notes

- AI outputs are assistive drafts — review before publishing.
- Generated images are stored in `backend/data/generated/` (git-ignored) and
  served via `/api/images/media/{file}`; old files auto-prune at 300.
- `.env` is git-ignored; `.env.example` lists variable names only.
