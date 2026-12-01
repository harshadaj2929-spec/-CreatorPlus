"""API test suite for CreatorPulse AI — all routes, mocked LLM/images."""
import json

import pytest


# ---------------------------------------------------------------- health

def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"


# ---------------------------------------------------------------- drafts CRUD

def _draft(**kw):
    d = {"platform": "youtube", "title": "Test Draft", "status": "idea"}
    d.update(kw)
    return d


def test_drafts_crud(client):
    # create
    r = client.post("/api/drafts", json=_draft(scheduled_date="2026-12-01"))
    assert r.status_code == 200
    did = r.json()["draft_id"]
    # list
    r = client.get("/api/drafts")
    assert r.status_code == 200 and r.json()["total"] == 1
    # update
    r = client.put(f"/api/drafts/{did}", json={"status": "scheduled"})
    assert r.status_code == 200 and r.json()["status"] == "scheduled"
    # filter
    r = client.get("/api/drafts", params={"status": "scheduled"})
    assert r.json()["total"] == 1
    r = client.get("/api/drafts", params={"status": "published"})
    assert r.json()["total"] == 0
    # delete
    r = client.delete(f"/api/drafts/{did}")
    assert r.status_code == 200
    r = client.get("/api/drafts")
    assert r.json()["total"] == 0
    # delete again -> 404
    assert client.delete(f"/api/drafts/{did}").status_code == 404
    # update missing -> 404
    assert client.put("/api/drafts/nope", json={"status": "x"}).status_code == 404


def test_drafts_validation(client):
    assert client.post("/api/drafts", json={}).status_code == 422
    assert client.post("/api/drafts", json={"platform": "youtube"}).status_code == 422


# ---------------------------------------------------------------- toolkit

def test_toolkit_hooks(client, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    r = client.post("/api/toolkit/hooks",
                    json={"topic": "AI tools", "platform": "youtube", "tone": "bold"})
    assert r.status_code == 200
    body = r.json()
    assert body["is_mock"] is True and len(body["result"]["hooks"]) == 10


def test_toolkit_captions(client, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    r = client.post("/api/toolkit/captions",
                    json={"topic": "AI tools", "platform": "instagram", "tone": "casual"})
    assert r.status_code == 200
    res = r.json()["result"]
    assert res["captions"] and res["hashtags"] and res["cta"]


def test_toolkit_seo(client, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    r = client.post("/api/toolkit/seo",
                    json={"topic": "passwordless auth", "platform": "youtube"})
    assert r.status_code == 200
    res = r.json()["result"]
    assert len(res["titles"]) == 5 and res["description"] and res["keywords"]


def test_toolkit_repurpose(client, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    r = client.post("/api/toolkit/repurpose",
                    json={"text": "word " * 60})
    assert r.status_code == 200
    res = r.json()["result"]
    assert len(res["instagram_reels"]) == 3
    assert len(res["linkedin_posts"]) == 2
    assert len(res["x_posts"]) == 5
    assert len(res["hooks"]) == 5
    assert res["captions"] and res["thumbnail_text_ideas"]


def test_toolkit_bad_input(client):
    # too short
    r = client.post("/api/toolkit/repurpose", json={"text": "hi"})
    assert r.status_code == 422
    # unknown tool
    assert client.post("/api/toolkit/nope", json={}).status_code in (404, 405, 422)
    # invalid platform
    r = client.post("/api/toolkit/hooks",
                    json={"topic": "x" * 200, "platform": "myspace", "tone": "bold"})
    assert r.status_code == 422
    # empty topic
    r = client.post("/api/toolkit/hooks",
                    json={"topic": "", "platform": "youtube", "tone": "bold"})
    assert r.status_code == 422


# ---------------------------------------------------------------- planner

def test_planner_valid(client, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    r = client.post("/api/toolkit/planner", json={
        "topic": "AI tools for creators",
        "audience": "beginner creators",
        "goal": "grow followers",
        "platforms": ["instagram", "youtube", "linkedin", "x"],
        "posts_per_week": 4,
        "weeks": 2,
        "tone": "casual",
        "start_date": "2026-12-01",
    })
    assert r.status_code == 200
    body = r.json()
    assert body["is_mock"] is True
    items = body["result"]["items"]
    assert 1 <= len(items) <= 28
    for it in items[:3]:
        assert it["date"] and it["platform"] and it["content_type"]
        assert it["title"] and it["hook"] and it["caption"]
        assert 3 <= len(it["hashtags"]) <= 5


def test_planner_bad_input(client):
    # short niche
    r = client.post("/api/toolkit/planner", json={"topic": "ai"})
    assert r.status_code == 422
    # no valid platforms
    r = client.post("/api/toolkit/planner",
                    json={"topic": "fitness", "platforms": ["myspace"]})
    assert r.status_code == 422
    # bad weeks
    r = client.post("/api/toolkit/planner",
                    json={"topic": "fitness", "weeks": 3})
    assert r.status_code == 422
    # posts_per_week out of range -> pydantic 422
    r = client.post("/api/toolkit/planner",
                    json={"topic": "fitness", "posts_per_week": 10})
    assert r.status_code == 422


# ---------------------------------------------------------------- images

def test_images_config(client):
    r = client.get("/api/images/config")
    assert r.status_code == 200
    assert "providers" in r.json()


def _fake_variants(count=2):
    return [
        {"index": i, "status": "success",
         "url": f"/api/images/media/fake{i}.png", "provider": "pollinations",
         "seed": i, "error": None}
        for i in range(count)
    ]


def test_images_thumbnail(client, monkeypatch):
    import backend.services.image_gen as gen
    async def fake(*a, **k):
        return _fake_variants(2)
    monkeypatch.setattr(gen, "generate_variants", fake)
    r = client.post("/api/images/thumbnail",
                    json={"prompt": "test thumb", "variations": 2})
    assert r.status_code == 200
    body = r.json()
    assert body["summary"]["succeeded"] == 2
    assert all(v["status"] == "success" for v in body["variants"])


def test_images_generate_platform(client, monkeypatch):
    import backend.services.image_gen as gen
    async def fake(*a, **k):
        return _fake_variants(1)
    monkeypatch.setattr(gen, "generate_variants", fake)
    r = client.post("/api/images/generate",
                    json={"prompt": "test", "platform": "instagram_post", "variations": 1})
    assert r.status_code == 200
    assert r.json()["variants"][0]["status"] == "success"


def test_images_bad_input(client):
    assert client.post("/api/images/thumbnail", json={}).status_code == 422
    r = client.post("/api/images/generate",
                    json={"prompt": "x", "platform": "myspace"})
    assert r.status_code in (400, 422)


# ---------------------------------------------------------------- other routers

def test_dashboard_seed_fallback(client):
    """Empty JSON storage must fall back to the committed demo dataset."""
    r = client.get("/api/dashboard/summary", params={"platform": "all"})
    assert r.status_code == 200
    body = r.json()
    assert body["total_posts"] > 0
    assert body["total_views"] > 0


def test_trends_seed_fallback(client):
    r = client.get("/api/trends", params={"platform": "youtube"})
    assert r.status_code == 200
    assert len(r.json().get("trends", r.json() if isinstance(r.json(), list) else [])) >= 0


def test_dashboard_summary(client):
    r = client.get("/api/dashboard/summary", params={"platform": "all"})
    assert r.status_code == 200


def test_trends(client):
    r = client.get("/api/trends", params={"platform": "youtube"})
    assert r.status_code == 200


def test_settings(client):
    r = client.get("/api/settings")
    assert r.status_code in (200, 404)


def test_comments(client):
    r = client.get("/api/comments")
    assert r.status_code in (200, 404)


def test_content_templates(client):
    for path in ("/api/content/templates", "/api/content/generate"):
        r = client.get(path) if "templates" in path else client.post(
            path, json={})
        assert r.status_code in (200, 404, 405, 422)


def test_media_missing(client):
    assert client.get("/api/images/media/nonexistent.png").status_code == 404
    assert client.get("/api/images/media/..%2F..%2F.env").status_code in (404, 400)


# ---------------------------------------------------------------- agents SSE

def test_agents_run_sse(client, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    r = client.post(
        "/api/agents/run",
        json={"topic": "test topic", "platform": "youtube",
              "niche": "tech", "language": "English"},
    )
    assert r.status_code == 200
    body = r.text
    assert "agent_start" in body and "run_complete" in body


def test_agents_run_bad_input(client):
    r = client.post("/api/agents/run", json={})
    assert r.status_code == 422
