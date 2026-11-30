# Testing

## Commands

```bash
# Backend API tests (20 tests, mocked LLM + image providers, temp JSON storage)
venv/Scripts/python -m pytest backend/tests -q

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

## Manual / frontend checks

Verified live in the browser (localhost:5173): Dashboard, AI Studio pipeline,
Creator Toolkit (all 4 tabs, real Groq output), Calendar & Drafts
(Board/List/Calendar + drag-drop), Thumbnail Studio, Image Studio
(per-variant states, retry, download).

Frontend unit/E2E tests (Vitest + React Testing Library, Playwright) are **not
yet added** — recommended follow-up. The E2E flow "Repurpose → Save All to
Drafts → Calendar → persists" was verified manually via the API and UI.
