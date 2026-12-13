# CreatorPulse AI

> **Agentic AI Content Studio** for YouTube, Instagram, X and LinkedIn creators.
> An 8-agent pipeline turns a one-line brief into a full content pack — scripts,
> SEO metadata, captions, verified images, a 7-day calendar and multi-platform
> repurposing — streamed live in the browser.

**Live:** https://creator-plus-beige.vercel.app · **API:** https://creatorpulse-ai-backend.onrender.com

---

## Problem statement

Creators juggle scripting, SEO, thumbnails, captions, repurposing and
scheduling across many disconnected tools. CreatorPulse collapses that into a
single agentic workflow: specialised AI agents research, strategise, write,
critique, optimise, visualise, repurpose and prepare publishing — with every
output saveable to drafts and a content calendar.

## Features

| Area | What it does |
|------|--------------|
| **AI Studio** (`/studio`) | 8-agent SSE pipeline: Research → Strategy → Writer → Critic → SEO → Visual → Repurpose → Publish. Live agent progress, per-agent result panels, JSON pack export, Save-to-Drafts / Add-to-Calendar. |
| **Creator Toolkit** (`/toolkit`) | Repurposing Engine (1 script → 3 IG Reels, 2 LinkedIn posts, 5 X posts, 5 hooks, captions+hashtags, thumbnail text ideas), Viral Hook Generator (10 hooks), Caption & Hashtag Generator, SEO & Title Optimizer — all structured JSON with copy/save actions. |
| **Thumbnail Studio** (`/thumbnails`) | AI YouTube thumbnail generator: Gemini Flash analyses title/description, Cloudflare Workers AI (FLUX.1-schnell) renders one relevant 1280×720 background, Pillow overlays exact headline text. Regenerate, edit headline, download PNG. |
| **Image Studio** (`/images`) | Platform-correct images for YouTube, LinkedIn, Instagram (feed/story), X (post/square); verified generation, honest per-variant states. |
| **Calendar & Drafts** (`/drafts`) | Kanban board, list view, and month calendar with drag-and-drop scheduling; drafts persist via Supabase or local JSON. |
| **Trend Explorer, Insights, Content Studio, Brand Profile, Settings** | Live trends (Tavily/YouTube), comment sentiment, template generator, brand voice, provider status. |

## Architecture

```
React 19 + Vite + Tailwind v4 (Vercel)
        │  /api/* via VITE_API_URL
        ▼
FastAPI backend (Render)
  routers/: agents · toolkit · images · drafts · trends · dashboard ·
            comments · content · settings
  services/:
    agents/      8 Pydantic agents + SSE orchestrator
    llm.py       Groq → Gemini → mock fallback chain
    toolkit.py   shared structured-call (JSON validate + 1 retry)
    image_gen.py Pollinations → HuggingFace → Picsum → labeled placeholder
    db.py        Supabase wrapper (graceful no-config fallback)
    data_access.py  local JSON storage
Storage: Supabase Postgres (optional) or backend/data/*.json
```

## Tech stack

FastAPI · Pydantic v2 · httpx · React 19 · Vite · Tailwind CSS v4 ·
Groq · Google Gemini · Pollinations.ai · Hugging Face Inference · Picsum ·
Tavily · YouTube Data API · Supabase · Render · Vercel · pytest · Vitest

## Setup

```bash
# Backend
python -m venv venv
venv/Scripts/activate            # Windows (venv/bin/activate on Unix)
pip install -r backend/requirements.txt
cp backend/.env.example backend/.env   # fill in keys
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload

# Frontend
cd frontend
npm install
npm run dev                      # http://localhost:5173 (proxies /api → :8000)
```

## Environment variables

All variables are documented with comments in `backend/.env.example`.
Frontend needs `VITE_API_URL` (production API origin).

| Variable | Purpose |
|----------|---------|
| `GROQ_API_KEY` / `GEMINI_API_KEY` | LLM providers (Groq primary, Gemini fallback) |
| `LLM_PROVIDER` / `LLM_MODEL` | Provider selection / model override |
| `POLLINATIONS_TOKEN` | Raises free Pollinations.ai image limits |
| `HUGGINGFACE_API_KEY` | Enables HF image fallback (FLUX.1-schnell, SDXL) |
| `TAVILY_API_KEY` / `YOUTUBE_API_KEY` | Live trend research |
| `SUPABASE_URL` / `SUPABASE_SERVICE_ROLE_KEY` | Persistent DB (drafts, projects) |
| `CORS_ORIGINS` | Allowed frontend origins |
| `RATE_LIMIT_RPM` | Per-IP rate limit |

## Testing

```bash
venv/Scripts/python -m pytest backend/tests -q   # 20 backend tests
cd frontend && npm test                          # Vitest + RTL smoke tests
```

See `TESTING.md` for the coverage table.

## Limitations & future scope

- Free-tier image quotas can yield labeled placeholders under heavy load;
  real provider keys raise limits substantially.
- Without Supabase, drafts live in local JSON (reset on Render restarts).
- Future: direct platform publishing APIs, analytics feedback into the Critic
  agent, team workspaces, A/B hook testing.

## Documentation

`DEPLOY.md` — deployment guide · `TESTING.md` — test coverage ·
`PROJECT_REPORT.md` — academic report · `DEMO_SCRIPT.md` — demo + viva Q&A
