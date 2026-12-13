"""
backend/services/thumbnail.py
-----------------------------
AI YouTube thumbnail generation.

Flow:
1. Gemini Flash analyses the video title/description and returns a structured
   thumbnail plan (topic, audience, visual concept, image prompt, headline).
2. Cloudflare Workers AI (FLUX.1-schnell) renders ONE text-free background.
3. Pillow resizes/crops to 1280x720 and overlays the headline with a bold font,
   outline and shadow so spelling is always exact.

Secrets are read from environment variables only:
- GEMINI_API_KEY                 (content understanding)
- CLOUDFLARE_ACCOUNT_ID          (Workers AI account)
- CLOUDFLARE_API_TOKEN           (Workers AI bearer token)
- THUMBNAIL_CF_MODEL             (optional model override)
- THUMBNAIL_CF_STEPS             (optional diffusion steps, 1-8)
"""

from __future__ import annotations

import base64
import binascii
import io
import json
import logging
import os
import re
from pathlib import Path

import httpx
from PIL import Image, ImageDraw, ImageFont, ImageOps
from pydantic import BaseModel, Field

from backend.services import llm
from backend.services.image_gen import GENERATED_DIR, detect_image_ext, store_image

logger = logging.getLogger(__name__)

WIDTH = 1280
HEIGHT = 720
DEFAULT_MODEL = "@cf/black-forest-labs/flux-1-schnell"
FONT_CANDIDATES = [
    Path(__file__).resolve().parents[1] / "assets" / "fonts" / "Poppins-ExtraBold.ttf",
    Path(__file__).resolve().parents[1] / "assets" / "fonts" / "Poppins-Bold.ttf",
]


class ThumbnailError(Exception):
    """User-facing thumbnail failure with an HTTP status code."""

    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


class ThumbnailPlan(BaseModel):
    topic: str
    audience: str
    visual_concept: str
    image_prompt: str = Field(..., max_length=2048)
    headline: str = Field(..., max_length=90)
    headline_color: str = "#FFFFFF"
    accent_color: str = "#FFD400"
    negative_prompt: str = ""
    composition: str = ""


# ---------------------------------------------------------------------------
# Content understanding (Gemini Flash)
# ---------------------------------------------------------------------------


def _extract_json(text: str) -> dict:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("LLM did not return a JSON object")
    return json.loads(cleaned[start : end + 1])


def _clean_headline(headline: str) -> str:
    text = re.sub(r"\s+", " ", headline or "").strip().strip('"')
    words = text.split()
    if len(words) > 8:
        text = " ".join(words[:8])
    return text[:90]


def _clean_image_prompt(prompt: str) -> str:
    text = re.sub(r"\s+", " ", prompt or "").strip()
    # FLUX must not render words/logos; text is composited later by Pillow.
    suffix = (
        "professional YouTube thumbnail background, high contrast, clear focal "
        "point, uncluttered composition, no text, no words, no letters, no "
        "numbers, no watermark, no logo, no signature, no UI screenshot"
    )
    if "no text" not in text.lower():
        text = f"{text}, {suffix}"
    return text[:2048]


async def analyze_content(title: str, description: str = "") -> ThumbnailPlan:
    """Use Gemini Flash to turn the video brief into a thumbnail plan."""
    title = (title or "").strip()
    if not title:
        raise ThumbnailError(400, "Video title is required.")

    description = (description or "").strip()[:12000]
    prompt = f"""You are a YouTube thumbnail strategist. Analyse the video below and
return ONLY valid JSON (no markdown) with this exact shape:

{{
  "topic": "main topic in <=12 words",
  "audience": "target audience in <=10 words",
  "visual_concept": "the single most interesting visual metaphor for this video",
  "image_prompt": "a vivid text-to-image prompt for a 16:9 thumbnail background; describe subject, action, setting, lighting, colours and composition; do NOT include any text/words/logos",
  "headline": "engaging thumbnail headline, max 6 words, truthful and specific",
  "headline_color": "hex colour for the headline text, high contrast on the background",
  "accent_color": "hex accent colour",
  "negative_prompt": "things to avoid",
  "composition": "where the headline should sit and what the focal point is"
}}

Rules:
- The thumbnail must represent THIS video, not a generic template.
- Prefer concrete objects/characters/scenes over abstractions.
- Headline must be readable in under 2 seconds.
- image_prompt must be safe for work and must not ask for text rendering.

Video title: {title}
Video description/script:
{description or '(none provided)'}
"""

    try:
        raw = await llm.complete_with_gemini(
            prompt=prompt,
            system="You output only strict JSON for thumbnail planning.",
            model="auto",
            max_tokens=1200,
            temperature=0.4,
        )
        data = _extract_json(raw)
        plan = ThumbnailPlan.model_validate(data)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Thumbnail content analysis failed: %s", exc)
        raise ThumbnailError(
            502, "AI content analysis failed. Check GEMINI_API_KEY and try again."
        ) from exc

    plan.headline = _clean_headline(plan.headline) or _clean_headline(title)
    plan.image_prompt = _clean_image_prompt(plan.image_prompt)
    return plan


# ---------------------------------------------------------------------------
# Cloudflare Workers AI image generation
# ---------------------------------------------------------------------------


def _cloudflare_config() -> tuple[str, str, str, int]:
    account_id = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    api_token = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    if not account_id or not api_token:
        raise ThumbnailError(
            503,
            "Cloudflare Workers AI is not configured. Set CLOUDFLARE_ACCOUNT_ID "
            "and CLOUDFLARE_API_TOKEN in the Render environment variables.",
        )
    model = os.environ.get("THUMBNAIL_CF_MODEL", "").strip() or DEFAULT_MODEL
    try:
        steps = int(os.environ.get("THUMBNAIL_CF_STEPS", "6"))
    except ValueError:
        steps = 6
    return account_id, api_token, model, max(1, min(steps, 8))


def _extract_cf_image(payload) -> str | None:
    """Find the base64 image in Cloudflare's model-specific response shape."""
    if isinstance(payload, dict):
        for key in ("image", "b64_json", "result"):
            value = payload.get(key)
            if isinstance(value, str) and len(value) > 100:
                return value
        result = payload.get("result")
        if isinstance(result, dict):
            for key in ("image", "b64_json"):
                value = result.get(key)
                if isinstance(value, str) and len(value) > 100:
                    return value
    return None


async def generate_base_image(plan: ThumbnailPlan) -> tuple[bytes, str]:
    """Generate ONE text-free thumbnail background via Cloudflare Workers AI."""
    account_id, api_token, model, steps = _cloudflare_config()
    url = (
        "https://api.cloudflare.com/client/v4/accounts/"
        f"{account_id}/ai/run/{model}"
    )
    payload = {"prompt": plan.image_prompt[:2048], "steps": steps}
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
    except httpx.HTTPError as exc:
        raise ThumbnailError(502, f"Cloudflare Workers AI request failed: {exc}") from exc

    if resp.status_code in (401, 403):
        raise ThumbnailError(
            502,
            "Cloudflare API token is invalid or missing Workers AI permissions.",
        )
    if resp.status_code == 429:
        raise ThumbnailError(
            429,
            "Cloudflare Workers AI free allocation or rate limit is exhausted. "
            "It resets daily at 00:00 UTC; no paid fallback was used.",
        )
    if resp.status_code >= 400:
        detail = resp.text[:300]
        raise ThumbnailError(502, f"Cloudflare Workers AI error {resp.status_code}: {detail}")

    try:
        data = resp.json()
    except ValueError as exc:
        raise ThumbnailError(502, "Cloudflare Workers AI returned invalid JSON.") from exc

    b64 = _extract_cf_image(data)
    if not b64:
        raise ThumbnailError(502, "Cloudflare Workers AI returned no image data.")
    try:
        image_bytes = base64.b64decode(b64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ThumbnailError(502, "Cloudflare Workers AI returned invalid image data.") from exc

    ext = detect_image_ext(image_bytes)
    if not ext:
        raise ThumbnailError(502, "Cloudflare Workers AI image failed validation.")
    return image_bytes, ext


# ---------------------------------------------------------------------------
# Pillow composition (1280x720 + headline)
# ---------------------------------------------------------------------------


def _hex_to_rgb(value: str, default=(255, 255, 255)) -> tuple[int, int, int]:
    text = (value or "").strip()
    if re.fullmatch(r"#[0-9a-fA-F]{6}", text):
        return tuple(int(text[i : i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]
    if re.fullmatch(r"#[0-9a-fA-F]{3}", text):
        return tuple(int(c * 2, 16) for c in text[1:])  # type: ignore[return-value]
    return default


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in FONT_CANDIDATES:
        if path.is_file():
            try:
                return ImageFont.truetype(str(path), size)
            except OSError:
                continue
    return ImageFont.load_default()


def _wrap_text(text: str, font, draw: ImageDraw.ImageDraw, max_width: int) -> list[str]:
    words = text.split()
    if not words:
        return [""]
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        if draw.textlength(candidate, font=font) <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines[:4]


def _fit_text(img: Image.Image, text: str, max_width: int, max_height: int):
    draw = ImageDraw.Draw(img)
    for size in range(150, 47, -4):
        font = _load_font(size)
        lines = _wrap_text(text, font, draw, max_width)
        line_height = int(size * 1.14)
        widest = max((draw.textlength(line, font=font) for line in lines), default=0)
        total_height = len(lines) * line_height
        if widest <= max_width and total_height <= max_height:
            return font, lines, line_height, size
    font = _load_font(48)
    lines = _wrap_text(text, font, draw, max_width)
    return font, lines, int(48 * 1.14), 48


def compose_thumbnail(
    base_bytes: bytes,
    *,
    headline: str,
    headline_color: str = "#FFFFFF",
) -> dict:
    """Resize/crop to 1280x720 and overlay the headline with Pillow."""
    img = Image.open(io.BytesIO(base_bytes)).convert("RGB")
    img = ImageOps.fit(img, (WIDTH, HEIGHT), method=Image.Resampling.LANCZOS)

    text = re.sub(r"\s+", " ", headline or "").strip() or "YouTube Thumbnail"
    max_width = int(WIDTH * 0.74)
    max_height = int(HEIGHT * 0.42)
    font, lines, line_height, font_size = _fit_text(img, text, max_width, max_height)

    draw = ImageDraw.Draw(img)
    x = 56
    y = 44
    stroke = max(4, font_size // 15)
    shadow_offset = max(4, font_size // 18)
    fill = _hex_to_rgb(headline_color, (255, 255, 255))

    for i, line in enumerate(lines):
        ly = y + i * line_height
        # Drop shadow for separation on busy backgrounds.
        draw.text(
            (x + shadow_offset, ly + shadow_offset),
            line,
            font=font,
            fill=(0, 0, 0),
        )
        # Bold fill with a dark outline for guaranteed readability.
        draw.text(
            (x, ly),
            line,
            font=font,
            fill=fill,
            stroke_width=stroke,
            stroke_fill=(0, 0, 0),
        )

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return {
        "bytes": buf.getvalue(),
        "ext": ".png",
        "width": WIDTH,
        "height": HEIGHT,
        "headline": text,
        "font_size": font_size,
    }


def _thumbnail_media_url(stored_url: str) -> str:
    """Rewrite /api/images/media/x -> /api/thumbnails/media/x."""
    name = stored_url.rsplit("/", 1)[-1]
    return f"/api/thumbnails/media/{name}"


# ---------------------------------------------------------------------------
# Public orchestration
# ---------------------------------------------------------------------------


async def generate_thumbnail(
    title: str,
    description: str = "",
    headline_override: str | None = None,
) -> dict:
    plan = await analyze_content(title, description)
    base_bytes, base_ext = await generate_base_image(plan)

    headline = _clean_headline(headline_override) if headline_override else plan.headline
    if not headline:
        headline = plan.headline
    composed = compose_thumbnail(
        base_bytes,
        headline=headline,
        headline_color=plan.headline_color,
    )

    base_url = _thumbnail_media_url(store_image(base_bytes, base_ext))
    final_url = _thumbnail_media_url(store_image(composed["bytes"], composed["ext"]))

    return {
        "image_url": final_url,
        "base_image_url": base_url,
        "headline": composed["headline"],
        "width": composed["width"],
        "height": composed["height"],
        "mime_type": "image/png",
        "provider": "cloudflare_workers_ai",
        "model": os.environ.get("THUMBNAIL_CF_MODEL", "").strip() or DEFAULT_MODEL,
        "image_prompt": plan.image_prompt,
        "analysis": {
            "topic": plan.topic,
            "audience": plan.audience,
            "visual_concept": plan.visual_concept,
            "composition": plan.composition,
            "accent_color": plan.accent_color,
        },
    }


def _resolve_media_path(image_url: str) -> Path:
    name = image_url.rsplit("/", 1)[-1]
    if not name or "/" in name or "\\" in name or ".." in name:
        raise ThumbnailError(400, "Invalid image URL.")
    path = GENERATED_DIR / name
    if not path.is_file():
        raise ThumbnailError(404, "Base thumbnail image not found. Generate a new thumbnail.")
    return path


async def update_headline(
    image_url: str,
    headline: str,
    headline_color: str = "#FFFFFF",
) -> dict:
    """Re-composite text onto an existing generated background (no new image call)."""
    path = _resolve_media_path(image_url)
    base_bytes = path.read_bytes()
    composed = compose_thumbnail(
        base_bytes,
        headline=headline,
        headline_color=headline_color,
    )
    final_url = _thumbnail_media_url(store_image(composed["bytes"], composed["ext"]))
    return {
        "image_url": final_url,
        "headline": composed["headline"],
        "width": composed["width"],
        "height": composed["height"],
        "mime_type": "image/png",
    }


async def thumbnail_config() -> dict:
    return {
        "provider": "cloudflare_workers_ai",
        "model": os.environ.get("THUMBNAIL_CF_MODEL", "").strip() or DEFAULT_MODEL,
        "configured": bool(
            os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
            and os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
        ),
        "output": {"width": WIDTH, "height": HEIGHT, "format": "png"},
        "free_tier": "Cloudflare Workers AI free allocation resets daily at 00:00 UTC",
    }
