# CreatorPulse AI ⚡

> **CreatorPulse AI** is a generative and agentic AI content studio for creators on YouTube, Instagram, X, and LinkedIn. A multi-agent pipeline — Research → Strategy → Writer → Visual → Critic → Repurpose — takes your brief and produces a full content pack: scripts, captions, image prompts, a 7-day calendar, and multi-platform repurposing, all streamed live in the browser.

---

> ⚠️ **SYNTHETIC DATA NOTICE**
> All demo creator profiles, posts, engagement metrics, comment sentiment, and trend data are **100 % synthetic / mock data** generated for UI demonstration. They are not real social media analytics.

---

## 🌟 Features

| Pillar | What it does |
|--------|-------------|
| **AI Studio** | Six specialised agents run in sequence; watch live progress, edit output, export a full content pack (PDF/ZIP) |
| **Trend Explorer** | Real-time trending topics via Tavily + YouTube Data API, cached to avoid quota waste |
| **Content Library** | Saved projects with status tracking (Idea → Drafted → Scheduled → Published) — stored in Supabase |
| **Audience Voice** | Comment sentiment breakdown and repeated viewer questions |
| **Brand Profile** | Save your tone, sample posts, and brand colors; every agent uses them |

### Agent pipeline

```
Brief (niche, platform, language, brand voice)
  └─ Research Agent   → real trending data (Tavily + YouTube API + HN RSS)
  └─ Strategy Agent   → angles, hooks, 7-day calendar
  └─ Writer Agent     → scripts, captions, threads (EN / HI / MR)
  └─ Visual Agent     → image prompts → Pollinations.ai / HuggingFace
  └─ Critic Agent     → scores each draft, loops max 2× until threshold passed
  └─ Repurpose Agent  → YouTube / Instagram / LinkedIn / X formats
```

All agents stream progress via **Server-Sent Events (SSE)** so you see output token-by-token.

---

## 🛠️ Tech Stack

**Frontend** — React 19 · Vite 8 · Tailwind CSS v4 · Framer Motion · Recharts · Lucide  
**Backend** — Python 3.12 · FastAPI · Pydantic v2 · Uvicorn · SSE-Starlette  
**LLM** — Groq `llama-3.3-70b` (primary) → Gemini Flash free tier (fallback) → mock templates (demo/offline)  
**Images** — Pollinations.ai (free, no key) → HuggingFace Inference (fallback)  
**TTS** — edge-tts (free, local subprocess) → browser `speechSynthesis` fallback  
**Search** — Tavily API (1 000 req/month free) + YouTube Data API v3  
**Database** — Supabase (Postgres, free tier) for projects, brand profiles, content library  
**Auth** — Anonymous per-browser UUID (Supabase-Auth-ready structure)

---

## 📂 Folder Structure

```
creatorpulse-ai-main/
├── backend/
│   ├── main.py                      # FastAPI app factory, CORS, routers
│   ├── requirements.txt             # Python deps
│   ├── .env.example                 # All required env var keys (never commit .env)
│   ├── routers/
│   │   ├── agents.py                # POST /api/agents/run  (SSE stream)
│   │   ├── images.py                # POST /api/images/generate
│   │   ├── brand.py                 # GET/POST /api/brand/profile
│   │   ├── projects.py              # CRUD /api/projects
│   │   ├── tts.py                   # POST /api/tts/speak
│   │   ├── dashboard.py, trends.py, comments.py, drafts.py, settings.py
│   │   └── content.py               # Legacy template fallback (demo mode)
│   └── services/
│       ├── llm.py                   # Groq → Gemini → mock abstraction
│       ├── db.py                    # Supabase client
│       ├── image_gen.py             # Pollinations → HuggingFace fallback
│       ├── tts.py                   # edge-tts → browser fallback signal
│       ├── rag.py                   # Simple RAG over saved brand content
│       ├── cache.py                 # In-memory TTL cache
│       ├── data_access.py           # JSON DAL (demo/sample data only)
│       ├── content_generator.py     # Legacy template engine (demo fallback)
│       └── agents/
│           ├── orchestrator.py      # Chains agents, emits SSE events
│           ├── base.py              # Pydantic-validated base + 1 retry
│           ├── research.py          # Research Agent
│           ├── strategy.py          # Strategy Agent
│           ├── writer.py            # Writer Agent
│           ├── visual.py            # Visual / image-prompt Agent
│           ├── critic.py            # Critic Agent (loops max 2×)
│           └── repurpose.py         # Repurpose Agent
├── frontend/
│   ├── src/
│   │   ├── api/apiClient.js         # Typed fetch client
│   │   ├── hooks/useAgentStream.js  # SSE streaming hook
│   │   ├── context/                 # Theme, Toast, Platform
│   │   ├── components/
│   │   │   ├── AgentPipeline.jsx    # Live agent timeline
│   │   │   ├── ImagePanel.jsx       # Image gen / download
│   │   │   ├── ABVariants.jsx       # A/B title + thumbnail
│   │   │   ├── ExportModal.jsx      # PDF / ZIP export
│   │   │   └── ui/                  # Button, Card, Skeleton, Tabs …
│   │   └── pages/
│   │       ├── AIStudio.jsx         # Main: Brief → Agents → Review → Export
│   │       ├── ContentLibrary.jsx   # Saved projects
│   │       ├── BrandProfile.jsx     # Brand voice memory
│   │       ├── Dashboard.jsx        # Analytics overview
│   │       ├── TrendExplorer.jsx
│   │       ├── CommentInsights.jsx
│   │       └── Settings.jsx
│   ├── vercel.json                  # SPA rewrite (all → index.html)
│   └── .env.example                 # VITE_API_URL=http://127.0.0.1:8000
├── render.yaml                      # Render Blueprint config
└── README.md
```

---

## ⚡ How to Run Locally

### Prerequisites

| Tool | Version |
|------|---------|
| Python | 3.10 – 3.12 |
| Node.js | 18 + |
| Git | any recent |

### 1 — Clone

```bash
git clone https://github.com/harshadaj2929-spec/-CreatorPlus.git
cd -CreatorPlus
```

### 2 — Backend environment

```bash
python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# macOS / Linux:
source venv/bin/activate

pip install -r backend/requirements.txt
```

### 3 — Environment variables

```bash
copy backend\.env.example backend\.env   # Windows
# or
cp backend/.env.example backend/.env     # macOS/Linux
```

Edit `backend/.env` and add your keys (see `.env.example` for descriptions).  
Minimum for local dev: `GROQ_API_KEY`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`.

### 4 — Start the backend

```bash
# From project root
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

| URL | Purpose |
|-----|---------|
| `http://127.0.0.1:8000/api/health` | Health check |
| `http://127.0.0.1:8000/docs` | Interactive Swagger UI |

### 5 — Start the frontend

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** — the Vite dev proxy routes all `/api` calls to port 8000.

### Full startup checklist

```
✅  venv activated
✅  pip install -r backend/requirements.txt
✅  backend/.env populated with keys
✅  uvicorn backend.main:app --reload         (Terminal 1)
✅  cd frontend && npm install && npm run dev  (Terminal 2)
✅  http://localhost:5173 opens in browser
```

---

## 🚀 Deployment

### Architecture

| Layer | Host | URL |
|-------|------|-----|
| Frontend (React + Vite) | Vercel | `https://your-app.vercel.app` |
| Backend (FastAPI) | Render (free) | `https://your-app.onrender.com` |
| Database | Supabase (free) | managed Postgres |

> ⚠️ **Render free tier** spins down after ~15 min of inactivity. The first request after sleep takes ~30 s (cold start). The frontend shows a "Server waking up…" state automatically.

> ⚠️ **Ephemeral disk** — Render's free tier does not persist files between deploys. Projects and brand profiles are stored in Supabase (not affected). Demo/sample JSON data is re-seeded at startup.

### Render environment variables to set

| Key | Value |
|-----|-------|
| `GROQ_API_KEY` | your Groq key |
| `GEMINI_API_KEY` | your Gemini key (fallback) |
| `TAVILY_API_KEY` | your Tavily key |
| `YOUTUBE_API_KEY` | your YouTube Data API v3 key |
| `SUPABASE_URL` | your Supabase project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | service role key (server-side only) |
| `CORS_ORIGINS` | `https://your-app.vercel.app,http://localhost:5173` |
| `LLM_PROVIDER` | `groq` |

### Render build & start commands

```
Build:  pip install -r backend/requirements.txt
Start:  uvicorn backend.main:app --host 0.0.0.0 --port $PORT
Health: /api/health
```

### Vercel environment variable

| Key | Value |
|-----|-------|
| `VITE_API_URL` | `https://your-app.onrender.com` |

### Smoke tests

```
✅  GET  /api/health                        → {"status":"healthy"}
✅  POST /api/agents/run                    → SSE stream starts
✅  GET  https://your-app.vercel.app/studio → HTTP 200 (SPA rewrite)
```

---

## 🗺️ Roadmap

- [ ] Real OAuth integrations (YouTube Analytics, Meta Graph, LinkedIn)
- [ ] Persistent file export storage (Supabase Storage buckets)
- [ ] Team workspaces and shared brand profiles
- [ ] Voice-to-brief (Whisper API transcription)
- [ ] Scheduled auto-publish via platform APIs

---

## 📄 License

MIT License — see [LICENSE](LICENSE).
