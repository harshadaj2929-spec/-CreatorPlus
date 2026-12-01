"""
backend/routers/images.py
---------------------------
AI image generation endpoints.

Every variant is generated through an independent, seed-unique request and
verified server-side (real image bytes, correct content-type, minimum size)
before being reported as successful.  Failed variants return
``status="error"`` with the reason — the UI never shows them as images.

Endpoints
---------
POST /api/images/thumbnail  — YouTube thumbnail generator (multi-variation)
POST /api/images/generate   — platform-specific image generator
GET  /api/images/config     — platform presets, styles, limits, providers
GET  /api/images/media/{f}  — serves a generated image file
"""

from __future__ import annotations

import logging
import os
import time
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from backend.services import image_gen
from backend.services.llm import complete as llm_complete, get_active_provider

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/images", tags=["images"])


# ---------------------------------------------------------------------------
# Platform presets — real, platform-correct dimensions
# ---------------------------------------------------------------------------

PLATFORM_PRESETS: dict[str, dict] = {
    "youtube": {"width": 1280, "height": 720, "label": "YouTube Thumbnail / Video Still"},
    "linkedin": {"width": 1200, "height": 627, "label": "LinkedIn Post Image"},
    "instagram_post": {"width": 1080, "height": 1080, "label": "Instagram Feed Post"},
    "instagram_story": {"width": 1080, "height": 1920, "label": "Instagram Story / Reel Cover"},
    "x_post": {"width": 1200, "height": 675, "label": "X (Twitter) Post Image"},
    "x_square": {"width": 1080, "height": 1080, "label": "X (Twitter) Square Image"},
}

STYLE_SUFFIXES: dict[str, str] = {
    "bold": "bold, high contrast, vibrant colours, eye-catching composition",
    "minimal": "minimalist, clean design, lots of negative space, subtle palette",
    "cinematic": "cinematic lighting, dramatic shadows, film still aesthetic",
    "cartoon": "cartoon illustration style, playful, colourful, friendly",
    "photorealistic": "photorealistic, professional photography, sharp detail",
    "illustration": "digital illustration, modern flat design, vector style",
    "neon": "neon glow, cyberpunk aesthetic, dark background, futuristic",
    "vintage": "vintage retro style, film grain, warm nostalgic tones",
}

MAX_VARIATIONS = 2


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------


class ThumbnailRequest(BaseModel):
    prompt: str = Field(..., min_length=3, max_length=1000)
    variations: int = Field(default=2, ge=1, le=MAX_VARIATIONS)
    style: str = Field(default="bold")
    enhance: bool = Field(default=True)
    text_overlay: str = Field(default="", max_length=120)


class GenerateRequest(BaseModel):
    prompt: str = Field(..., min_length=3, max_length=1000)
    platform: str = Field(default="instagram_post")
    variations: int = Field(default=2, ge=1, le=MAX_VARIATIONS)
    style: str = Field(default="bold")
    enhance: bool = Field(default=True)


# ---------------------------------------------------------------------------
# In-memory rate limiter (per client IP)
# ---------------------------------------------------------------------------

_rate_buckets: dict[str, list[float]] = {}
MAX_REQUESTS_PER_MINUTE = 12  # each request can fan out to 6 image jobs


def _check_rate_limit(client_ip: str) -> None:
    now = time.time()
    window = now - 60
    hits = [t for t in _rate_buckets.get(client_ip, []) if t > window]
    if len(hits) >= MAX_REQUESTS_PER_MINUTE:
        raise HTTPException(
            status_code=429,
            detail="Too many image requests. Please wait a minute and try again.",
        )
    hits.append(now)
    _rate_buckets[client_ip] = hits


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _enhance_prompt(raw_prompt: str, style: str) -> str:
    """Use the configured LLM to expand a short prompt into a vivid image prompt.

    Returns the raw prompt unchanged when no real LLM provider is available.
    """
    if get_active_provider() == "mock":
        return raw_prompt

    try:
        enhanced = await llm_complete(
            prompt=(
                "Rewrite the following image prompt into a single, vivid, "
                "detailed prompt for a text-to-image model. Include composition, "
                "lighting, colour palette, mood, and style. Keep it under 400 "
                "characters. Return ONLY the prompt text, no quotes or commentary.\n\n"
                f"Prompt: {raw_prompt}\nStyle: {style}"
            ),
            system="You are an expert prompt engineer for AI image generation.",
            max_tokens=200,
            temperature=0.8,
        )
        cleaned = enhanced.strip().strip('"').strip()
        return cleaned[:500] if len(cleaned) > 10 else raw_prompt
    except Exception as exc:
        logger.warning("Prompt enhancement failed: %s", exc)
        return raw_prompt


def _summarise(variants: list[dict]) -> dict:
    """Accurate counts — never report success for failed variants."""
    ok = [v for v in variants if v.get("status") == "success"]
    failed = [v for v in variants if v.get("status") != "success"]
    return {
        "total": len(variants),
        "succeeded": len(ok),
        "failed": len(failed),
        "errors": [v.get("error") for v in failed if v.get("error")],
    }


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get("/config")
async def get_image_config():
    """Return platform presets, style presets, limits and active providers."""
    providers = ["pollinations"]
    if os.environ.get("HUGGINGFACE_API_KEY", "").strip():
        providers.append("huggingface")
    if os.environ.get("POLLINATIONS_TOKEN", "").strip():
        providers[0] += " (token)"

    return {
        "platforms": PLATFORM_PRESETS,
        "styles": [
            {"id": k, "label": k.replace("_", " ").title()}
            for k in STYLE_SUFFIXES
        ],
        "max_variations": MAX_VARIATIONS,
        "providers": providers,
        "llm_enhancement": get_active_provider() != "mock",
    }


@router.post("/thumbnail")
async def generate_thumbnail(body: ThumbnailRequest, request: Request):
    """Generate YouTube thumbnail variations — each verified independently."""
    _check_rate_limit(request.client.host if request.client else "unknown")

    prompt = body.prompt.strip()
    if body.enhance:
        prompt = await _enhance_prompt(prompt, body.style)

    # Thumbnail-specific composition guidance
    thumb_prompt = (
        f"{prompt}, YouTube thumbnail style, bold readable focal point, "
        f"high contrast, 16:9 composition"
    )
    if body.text_overlay:
        thumb_prompt += f", space reserved for text overlay: '{body.text_overlay}'"

    variants = await image_gen.generate_variants(
        prompt=thumb_prompt,
        width=1280,
        height=720,
        count=body.variations,
        style_suffix=STYLE_SUFFIXES.get(body.style, STYLE_SUFFIXES["bold"]),
    )

    summary = _summarise(variants)
    return {
        "variants": variants,
        "summary": summary,
        "enhanced_prompt": prompt,
    }


@router.post("/generate")
async def generate_platform_image(body: GenerateRequest, request: Request):
    """Generate platform-specific images (YouTube, LinkedIn, Instagram, X)."""
    _check_rate_limit(request.client.host if request.client else "unknown")

    preset = PLATFORM_PRESETS.get(body.platform)
    if not preset:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown platform '{body.platform}'. Valid: {list(PLATFORM_PRESETS)}",
        )

    prompt = body.prompt.strip()
    if body.enhance:
        prompt = await _enhance_prompt(prompt, body.style)

    full_prompt = f"{prompt}, {preset['label']}"

    variants = await image_gen.generate_variants(
        prompt=full_prompt,
        width=preset["width"],
        height=preset["height"],
        count=body.variations,
        style_suffix=STYLE_SUFFIXES.get(body.style, STYLE_SUFFIXES["bold"]),
    )

    summary = _summarise(variants)
    return {
        "variants": variants,
        "platform": body.platform,
        "width": preset["width"],
        "height": preset["height"],
        "summary": summary,
        "enhanced_prompt": prompt,
    }


@router.get("/media/{filename}")
async def serve_media(filename: str):
    """Serve a generated image. Path-traversal safe."""
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    path = image_gen.GENERATED_DIR / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(path)
