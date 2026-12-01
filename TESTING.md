# Testing

## Commands

```bash
# Backend API tests (22 tests, mocked LLM + image providers, temp JSON storage)
venv/Scripts/python -m pytest backend/tests -q

# Frontend tests (Vitest + React Testing Library, mocked API client)
cd frontend && npm test        # = vitest run

# Frontend production build
cd frontend && npm run build

# Backend compile check
python -m compileall -q backend
```

## Backend test coverage (`backend/tests/test_api.py`)

| Area | Cases | Status |
|------|-------|--------|
| Health | `/api/health` returns healthy | ✅ pass |
| Drafts CRUD | create/list/update/delete, filters, 404s, 422 validation | ✅ pass |
| Toolkit — Repurpose | 3 reels / 2 LinkedIn / 5 X / 5 hooks / captions / thumbnails (mock) | ✅ pass |
| Toolkit — Hooks | 10 hooks, valid shape (mock) | ✅ pass |
| Toolkit — Captions | captions + hashtags + CTA (mock) | ✅ pass |
| Toolkit — SEO | 5 titles, description, tags, keywords (mock) | ✅ pass |
| Toolkit — bad input | short text 422, unknown tool 404/422, invalid platform 422, empty topic 422 | ✅ pass |
| Images — config | presets/providers endpoint | ✅ pass |
| Images — thumbnail | mocked variants, success summary | ✅ pass |
| Images — platform gen | instagram_post preset, mocked variants | ✅ pass |
| Images — bad input | missing fields 422, unknown platform 400/422 | ✅ pass |
| Images — media | missing file 404, path traversal blocked | ✅ pass |
| Dashboard | `/api/dashboard/summary` | ✅ pass |
| Trends | `/api/trends` | ✅ pass |
| Settings / Comments / Content | route availability | ✅ pass |
| Agents SSE | `/api/agents/run` streams agent_start…run_complete (mock LLM), bad input 422 | ✅ pass |

Storage isolation: `conftest.py` redirects `data_access.DATA_DIR` to a pytest
tmp dir — real `backend/data/*.json` is never touched. LLM is forced to mock
via `LLM_PROVIDER=mock`; image providers are monkeypatched — no API quota used.

## Frontend tests (`frontend/src/test/smoke.test.jsx`)

| Case | Covers | Status |
|------|--------|--------|
| Toolkit renders 4 tabs | Repurpose/Hooks/Captions/SEO tab bar | ✅ pass |
| Toolkit mocked results | `runToolkitTool` mock → hooks render | ✅ pass |
| Calendar view | drafts render on scheduled date (Board/List/Calendar toggle) | ✅ pass |

Run with `cd frontend && npm test`. Providers (Theme/Toast/Platform) are
wrapped; `apiClient` is fully mocked — no network calls.

## Manual checks performed

Verified live in the browser (localhost:5173): Dashboard, AI Studio pipeline,
Creator Toolkit (all 4 tabs, real Groq output), Calendar & Drafts
(Board/List/Calendar + drag-drop), Thumbnail Studio, Image Studio
(per-variant states, retry, download). E2E flow "Repurpose → Save All to
Drafts → Calendar → persists" verified via API + UI.

Not yet covered: Playwright browser E2E, per-page smoke tests for
Dashboard/Trends/AgentStudio/ThumbnailStudio/ImageStudio/CommentInsights/
Settings (pages verified manually instead).
