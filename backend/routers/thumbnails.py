"""
backend/routers/thumbnails.py
-----------------------------
AI YouTube thumbnail generator endpoints.

Endpoints
---------
GET  /api/thumbnails/config   — provider/model/config status
POST /api/thumbnails/generate — analyse content + generate ONE thumbnail
POST /api/thumbnails/text     — re-overlay headline on an existing background
GET  /api/thumbnails/media/{filename} — serve generated thumbnail files
"""

from __future__ import annotations

import logging
import time

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from backend.services import thumbnail as thumb_service
from backend.services.image_gen import GENERATED_DIR

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/thumbnails", tags=["thumbnails"])


class ThumbnailGenerateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(default="", max_length=12000)
    headline: str | None = Field(default=None, max_length=90)


class ThumbnailTextRequest(BaseModel):
    image_url: str = Field(..., min_length=5, max_length=300)
    headline: str = Field(..., min_length=1, max_length=90)
    headline_color: str = Field(default="#FFFFFF", max_length=7)


# In-memory per-IP rate limits (Render free tier protection).
_generate_buckets: dict[str, list[float]] = {}
_text_buckets: dict[str, list[float]] = {}
GENERATE_LIMIT_PER_MINUTE = 6
TEXT_LIMIT_PER_MINUTE = 30


def _check_rate_limit(bucket: dict[str, list[float]], client_ip: str, limit: int, label: str) -> None:
    now = time.time()
    hits = [t for t in bucket.get(client_ip, []) if t > now - 60]
    if len(hits) >= limit:
        raise HTTPException(
            status_code=429,
            detail=f"Too many {label} requests. Please wait a minute and try again.",
        )
    hits.append(now)
    bucket[client_ip] = hits


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.get("/config")
async def get_thumbnail_config():
    return await thumb_service.thumbnail_config()


@router.post("/generate")
async def generate_thumbnail(body: ThumbnailGenerateRequest, request: Request):
    _check_rate_limit(_generate_buckets, _client_ip(request), GENERATE_LIMIT_PER_MINUTE, "thumbnail")
    try:
        return await thumb_service.generate_thumbnail(
            title=body.title,
            description=body.description,
            headline_override=body.headline,
        )
    except thumb_service.ThumbnailError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except Exception as exc:  # noqa: BLE001
        logger.error("Thumbnail generation failed: %s", exc)
        raise HTTPException(status_code=500, detail="Thumbnail generation failed unexpectedly.") from exc


@router.post("/text")
async def update_thumbnail_text(body: ThumbnailTextRequest, request: Request):
    _check_rate_limit(_text_buckets, _client_ip(request), TEXT_LIMIT_PER_MINUTE, "text update")
    try:
        return await thumb_service.update_headline(
            image_url=body.image_url,
            headline=body.headline,
            headline_color=body.headline_color,
        )
    except thumb_service.ThumbnailError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except Exception as exc:  # noqa: BLE001
        logger.error("Thumbnail text update failed: %s", exc)
        raise HTTPException(status_code=500, detail="Thumbnail text update failed unexpectedly.") from exc


@router.get("/media/{filename}")
async def serve_thumbnail_media(filename: str):
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    path = GENERATED_DIR / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Thumbnail not found")
    return FileResponse(path)
