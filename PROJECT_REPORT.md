# CreatorPulse AI — Project Report

## Abstract

CreatorPulse AI is an agentic AI content-creation platform for social-media
creators. A central orchestrator coordinates eight specialised agents —
Research, Strategy, Writer, Critic, SEO, Visual, Repurpose and Publish — that
collaborate over Server-Sent Events to turn a short brief into a complete,
platform-ready content pack. The platform additionally provides standalone AI
tools for content repurposing, viral hooks, captions/hashtags, SEO optimisation,
an AI content planner, and a drafts + content-calendar
system with persistent storage.

## Objectives

- Automate the end-to-end content workflow from idea to publish-ready assets.
- Demonstrate multi-agent collaboration with structured, validated outputs.
- Remain deployable entirely on free-tier infrastructure (Render + Vercel +
  free AI/image APIs) with graceful degradation and no fake outputs.

## System design

- **Frontend**: React 19 + Vite + Tailwind v4 SPA. Consumes the agent pipeline
  via SSE, renders per-variant image states, and provides Board / List /
  Calendar views for drafts with drag-and-drop scheduling.
- **Backend**: FastAPI with one router per domain (agents, toolkit, images,
  drafts, trends, dashboard, comments, content, settings).
  - `services/llm.py` — provider chain Groq → Gemini → deterministic mock,
    tracking the actual provider per call.
  - `services/agents/*` — eight Pydantic-structured agents orchestrated over
    Server-Sent Events.
  - `services/toolkit.py` — shared structured-call helper: prompt templates,
    Pydantic validation, one automatic retry on malformed JSON.
  - `services/image_gen.py` — verified image pipeline: downloads real bytes,
    validates magic bytes/content-type/size, stores files, and falls back
    Pollinations → Hugging Face → Picsum → clearly labeled placeholder.
  - `services/db.py` — Supabase wrapper that degrades gracefully to local
    JSON storage when credentials are absent.
- **Storage**: Supabase Postgres when configured; otherwise JSON files under
  `backend/data/`.

## Modules

AI Studio (agent pipeline), Creator Toolkit (4 structured tools), AI Content Planner, Calendar & Drafts, Trend Explorer, Content Studio,
Comment Insights, Brand Profile, Settings.

## Technologies used

FastAPI, Pydantic v2, httpx, pytest · React 19, Vite, Tailwind CSS v4,
Vitest, React Testing Library · Groq, Google Gemini, Pollinations.ai,
Hugging Face Inference, Picsum, Tavily, YouTube Data API · Supabase ·
Render, Vercel.

## Testing

20 backend pytest cases covering every API route, CRUD operations, input
validation (422/404), SSE pipeline streaming, mocked LLM/image providers and
isolated temp storage; 3 frontend Vitest smoke tests covering the Toolkit
result flow and Calendar rendering. All tests pass; live smoke tests were run
against the deployed URLs.

## Results

All application pages load on the live deployment. The Toolkit returns real
LLM output (Groq). The content planner returns validated structured calendars; image generation remains available behind feature flags.

## Limitations

- Free-tier rate limits can produce throttling; AI image generation is disabled by default because free image APIs are heavily rate-limited on free hosting.
- Without Supabase, drafts are stored in ephemeral JSON and reset on Render
  restarts/redeploys.
- Free hosting cold starts (~30–60 s) are mitigated by a client-side
  wake-up retry.

## Future scope

Re-enable verified AI image/thumbnail generation with paid/provider keys, direct platform publishing APIs (YouTube/LinkedIn/Meta), analytics feedback
into the Critic agent, A/B testing of hooks, team workspaces, vector-DB brand
memory.

## Conclusion

CreatorPulse demonstrates a production-shaped agentic system — specialised
agents, validated structured outputs, verified media generation and honest
degradation — deployable entirely on free infrastructure, making advanced AI
content workflows accessible to individual creators.
