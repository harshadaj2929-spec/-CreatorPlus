import io

from PIL import Image

from backend.services import thumbnail as thumb_service


def _solid_png(size=(64, 64), color=(180, 40, 40)) -> bytes:
    img = Image.new("RGB", size, color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_compose_thumbnail_outputs_1280x720_png():
    composed = thumb_service.compose_thumbnail(
        _solid_png(),
        headline="AI Thumbnail Test",
        headline_color="#FFFFFF",
    )
    assert composed["width"] == 1280
    assert composed["height"] == 720
    assert composed["ext"] == ".png"
    img = Image.open(io.BytesIO(composed["bytes"]))
    assert img.format == "PNG"
    assert img.size == (1280, 720)


def test_thumbnail_config_reports_cloudflare(client, monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "acct_test")
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "token_test")
    r = client.get("/api/thumbnails/config")
    assert r.status_code == 200
    body = r.json()
    assert body["provider"] == "cloudflare_workers_ai"
    assert body["configured"] is True
    assert body["output"] == {"width": 1280, "height": 720, "format": "png"}


def test_thumbnail_generate_validation(client):
    assert client.post("/api/thumbnails/generate", json={}).status_code == 422
    assert client.post("/api/thumbnails/generate", json={"title": "ab"}).status_code == 422


def test_thumbnail_generate_success(client, monkeypatch):
    async def fake_generate(title, description="", headline_override=None):
        return {
            "image_url": "/api/thumbnails/media/final.png",
            "base_image_url": "/api/thumbnails/media/base.jpg",
            "headline": headline_override or "Generated Headline",
            "width": 1280,
            "height": 720,
            "mime_type": "image/png",
            "provider": "cloudflare_workers_ai",
            "model": "@cf/black-forest-labs/flux-1-schnell",
            "image_prompt": "test prompt",
            "analysis": {"topic": "test", "audience": "testers", "visual_concept": "test"},
        }

    monkeypatch.setattr(thumb_service, "generate_thumbnail", fake_generate)
    r = client.post(
        "/api/thumbnails/generate",
        json={"title": "My YouTube video", "description": "A useful description"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["width"] == 1280
    assert body["height"] == 720
    assert body["headline"] == "Generated Headline"


def test_thumbnail_generate_maps_quota_error(client, monkeypatch):
    async def fake_generate(*args, **kwargs):
        raise thumb_service.ThumbnailError(429, "free allocation exhausted")

    monkeypatch.setattr(thumb_service, "generate_thumbnail", fake_generate)
    r = client.post("/api/thumbnails/generate", json={"title": "Quota test video"})
    assert r.status_code == 429
    assert "free allocation" in r.json()["detail"]


def test_thumbnail_text_update(client, monkeypatch):
    async def fake_update(image_url, headline, headline_color="#FFFFFF"):
        return {
            "image_url": "/api/thumbnails/media/updated.png",
            "headline": headline,
            "width": 1280,
            "height": 720,
            "mime_type": "image/png",
        }

    monkeypatch.setattr(thumb_service, "update_headline", fake_update)
    r = client.post(
        "/api/thumbnails/text",
        json={"image_url": "/api/thumbnails/media/base.jpg", "headline": "New Headline"},
    )
    assert r.status_code == 200
    assert r.json()["headline"] == "New Headline"
    assert client.post(
        "/api/thumbnails/text",
        json={"image_url": "/api/thumbnails/media/base.jpg"},
    ).status_code == 422
