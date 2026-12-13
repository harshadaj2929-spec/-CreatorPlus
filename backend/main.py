"""
CreatorPulse AI — Generative & Agentic Content Studio
-------------------------------------------------------
FastAPI server powering the multi-agent content generation pipeline.

Architecture:
- /api/agents      — Agentic pipeline with SSE streaming
- /api/images      — AI image generation (Pollinations → HuggingFace fallback)
- /api/brand       — Brand Voice Memory (stored in Supabase)
- /api/projects    — Content Library CRUD (Supabase)
- /api/tts         — Text-to-speech (edge-tts → browser fallback)
- /api/trends      — Trend data (cached, real API sources)
- /api/dashboard   — Analytics overview
- /api/health      — Health + provider status
"""

import os

# Load .env for local dev (no-op in production)
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
except ImportError:
    pass

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.services import data_access
from backend.routers import (
    agents,
    dashboard,
    trends,
    content,
    drafts,
    comments,
    settings,
    images,
    toolkit,
    brand,
    thumbnails,
)

app = FastAPI(
    title="CreatorPulse AI API",
    description="Generative & Agentic Content Studio — multi-agent pipeline with real LLM backends",
    version="2.0.0",
)

# CORS
_raw_origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173"
)
ALLOWED_ORIGINS = [o.strip() for o in _raw_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Core routers (always present)
app.include_router(agents.router)
app.include_router(dashboard.router)
app.include_router(trends.router)
app.include_router(content.router)
app.include_router(drafts.router)
app.include_router(comments.router)
app.include_router(settings.router)
app.include_router(brand.router)
app.include_router(thumbnails.router)
if os.environ.get("ENABLE_IMAGES", "false").lower() == "true":
    app.include_router(images.router)
app.include_router(toolkit.router)


@app.get("/")
def root():
    return {
        "app": "CreatorPulse AI",
        "version": "2.0.0",
        "status": "operational",
        "metadata": data_access.get_system_metadata(),
    }


@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "version": "2.0.0",
        "metadata": data_access.get_system_metadata(),
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)

