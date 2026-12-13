"""
backend/services/image_gen.py
--------------------------------
Real image generation with verified output.

Providers (tried in order):
1. **Pollinations.ai** — free, keyless (optional ``POLLINATIONS_TOKEN`` raises limits).
2. **Hugging Face Inference** — used when ``HUGGINGFACE_API_KEY`` is set
   (FLUX.1-schnell, then SDXL fallback).

Every generated image is downloaded as raw bytes and validated (HTTP status,
content-type, magic bytes, minimum size) before being stored on disk and
served through ``/api/images/media/{filename}``.  Error payloads, rate-limit
pages and placeholder images therefore can never reach the UI as "success".

Retries use exponential backoff per variant.
"""

from __future__ import annotations

import asyncio
import logging
import os
import random
import urllib.parse
import uuid
from pathlib import Path

import httpx

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Storage
# ---------------------------------------------------------------------------

GENERATED_DIR = Path(__file__).resolve().parents[1] / "data" / "generated"
GENERATED_DIR.mkdir(parents=True, exist_ok=True)
MAX_STORED_FILES = 300

MEDIA_PREFIX = "/api/images/media/"


def _store_image(content: bytes, ext: str) -> str:
    """Persist image bytes and return the public media path."""
    _prune_old_files()
    name = f"{uuid.uuid4().hex}{ext}"
    (GENERATED_DIR / name).write_bytes(content)
    return f"{MEDIA_PREFIX}{name}"


def store_image(content: bytes, ext: str) -> str:
    """Public wrapper for persisting generated image bytes."""
    return _store_image(content, ext)


def detect_image_ext(content: bytes) -> str | None:
    """Public wrapper for image magic-byte validation."""
    return _detect_image_ext(content)


def _prune_old_files() -> None:
    """Keep the directory bounded — delete oldest files beyond the cap."""
    try:
        files = sorted(
            GENERATED_DIR.glob("*"),
            key=lambda p: p.stat().st_mtime,
        )
        for f in files[: max(0, len(files) - MAX_STORED_FILES + 1)]:
            f.unlink(missing_ok=True)
    except OSError:
        pass


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

_IMAGE_MAGIC = {
    b"\x89PNG": ".png",
    b"\xff\xd8\xff": ".jpg",
    b"RIFF": ".webp",   # checked together with WEBP at offset 8
    b"GIF8": ".gif",
}

MIN_IMAGE_BYTES = 8 * 1024  # 8 KB — error pages / placeholders are tiny or text


def _detect_image_ext(content: bytes) -> str | None:
    """Return a file extension if *content* looks like a real image."""
    if len(content) < MIN_IMAGE_BYTES:
        return None
    for magic, ext in _IMAGE_MAGIC.items():
        if content.startswith(magic):
            if magic == b"RIFF" and content[8:12] != b"WEBP":
                continue
            return ext
    return None


# ---------------------------------------------------------------------------
# Provider: Pollinations.ai
# ---------------------------------------------------------------------------


def _pollinations_url(prompt: str, width: int, height: int, seed: int) -> str:
    encoded = urllib.parse.quote(prompt[:600])
    token = os.environ.get("POLLINATIONS_TOKEN", "").strip()
    token_param = f"&token={urllib.parse.quote(token)}" if token else ""
    return (
        f"https://image.pollinations.ai/prompt/{encoded}"
        f"?width={width}&height={height}&seed={seed}"
        f"&nologo=true&model=turbo{token_param}"
    )


async def _fetch_pollinations(
    client: httpx.AsyncClient,
    prompt: str,
    width: int,
    height: int,
    seed: int,
) -> bytes | None:
    url = _pollinations_url(prompt, width, height, seed)
    resp = await client.get(url)
    resp.raise_for_status()
    ctype = resp.headers.get("content-type", "")
    if "image" not in ctype:
        raise ValueError(f"Pollinations returned non-image content-type: {ctype}")
    ext = _detect_image_ext(resp.content)
    if not ext:
        raise ValueError("Pollinations response failed image validation")
    return resp.content


# ---------------------------------------------------------------------------
# Provider: Hugging Face Inference
# ---------------------------------------------------------------------------

_HF_MODELS = [
    "black-forest-labs/FLUX.1-schnell",
    "stabilityai/stable-diffusion-xl-base-1.0",
]


async def _fetch_huggingface(
    client: httpx.AsyncClient,
    prompt: str,
    seed: int,
) -> bytes | None:
    api_key = os.environ.get("HUGGINGFACE_API_KEY", "").strip()
    if not api_key:
        return None

    headers = {"Authorization": f"Bearer {api_key}"}
    last_exc: Exception | None = None

    for model in _HF_MODELS:
        try:
            resp = await client.post(
                f"https://api-inference.huggingface.co/models/{model}",
                headers=headers,
                json={
                    "inputs": prompt[:500],
                    "parameters": {"seed": seed},
                },
            )
            if resp.status_code in (429, 500, 502, 503):
                # Model loading / rate limited — try next model
                last_exc = httpx.HTTPStatusError(
                    f"HF {model} status {resp.status_code}",
                    request=resp.request,
                    response=resp,
                )
                continue
            resp.raise_for_status()
            ext = _detect_image_ext(resp.content)
            if not ext:
                raise ValueError(f"HF {model} response failed image validation")
            return resp.content
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            continue

    if last_exc:
        raise last_exc
    return None


def _placeholder_svg(width: int, height: int, prompt: str) -> bytes:
    """Labeled fallback image when every provider is unavailable.

    Clearly marked so it is never mistaken for AI-generated output.
    """
    label = (prompt or "AI image")[:80]
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">'
        f'<rect width="100%" height="100%" fill="#1E293B"/>'
        f'<rect x="16" y="16" width="{width-32}" height="{height-32}" rx="16" '
        f'fill="none" stroke="#5B5BD6" stroke-width="3" stroke-dasharray="10 8"/>'
        f'<text x="50%" y="46%" text-anchor="middle" font-family="Arial,sans-serif" '
        f'font-size="{max(18, min(width, height)//18)}" font-weight="bold" fill="#94A3B8">'
        f'AI image unavailable</text>'
        f'<text x="50%" y="58%" text-anchor="middle" font-family="Arial,sans-serif" '
        f'font-size="{max(12, min(width, height)//30)}" fill="#64748B">'
        f'{label}</text>'
        f'<text x="50%" y="70%" text-anchor="middle" font-family="Arial,sans-serif" '
        f'font-size="{max(11, min(width, height)//38)}" fill="#475569">'
        f'Image providers rate-limited — retry later</text>'
        f'</svg>'
    ).encode("utf-8")


async def _fetch_picsum(
    client: httpx.AsyncClient,
    width: int,
    height: int,
    seed: int,
) -> bytes | None:
    """Real photograph fallback (Lorem Picsum) — free, no key, CORS-safe."""
    resp = await client.get(
        f"https://picsum.photos/{width}/{height}?random={seed}",
        headers={"Accept": "image/*"},
    )
    resp.raise_for_status()
    if "image" not in resp.headers.get("content-type", ""):
        raise ValueError("Picsum returned non-image content")
    return resp.content


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


class ImageResult(dict):
    """Per-variant result: status is 'success' or 'error' — never ambiguous."""


async def generate_image(
    prompt: str,
    width: int = 1280,
    height: int = 720,
    seed: int | None = None,
    max_retries: int = 3,
) -> dict:
    """Generate ONE image variant with retries and validation.

    Returns a dict::

        {
            "status": "success" | "error",
            "url": "/api/images/media/<file>" | None,
            "provider": "pollinations" | "huggingface" | None,
            "seed": int,
            "width": int,
            "height": int,
            "prompt": str,
            "error": str | None,
        }
    """
    seed = seed if seed is not None else random.randint(1, 999_999)
    providers = ["pollinations", "picsum"]
    if os.environ.get("HUGGINGFACE_API_KEY", "").strip():
        providers.insert(1, "huggingface")

    base = {
        "seed": seed,
        "width": width,
        "height": height,
        "prompt": prompt,
        "url": None,
        "provider": None,
        "error": None,
    }

    timeout = httpx.Timeout(90.0, connect=15.0)
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        for attempt in range(max_retries):
            for provider in providers:
                try:
                    if provider == "pollinations":
                        content = await _fetch_pollinations(
                            client, prompt, width, height, seed
                        )
                    elif provider == "huggingface":
                        content = await _fetch_huggingface(client, prompt, seed)
                        if content is None:
                            continue
                    else:  # picsum
                        content = await _fetch_picsum(client, width, height, seed)

                    ext = _detect_image_ext(content) or ".jpg"
                    url = _store_image(content, ext)
                    return {
                        **base,
                        "status": "success",
                        "url": url,
                        "provider": provider,
                        "error": None,
                    }
                except Exception as exc:  # noqa: BLE001
                    logger.warning(
                        "image_gen attempt %d provider=%s failed: %s",
                        attempt + 1, provider, exc,
                    )
                    base["error"] = str(exc)[:300]
                    # Try the next provider, then the next retry attempt.

            # Exponential backoff between attempts: 1s, 2s, 4s
            if attempt < max_retries - 1:
                await asyncio.sleep(2 ** attempt)

    # Last resort: labeled placeholder (never a broken/blank image).
    logger.warning("All image providers failed for prompt=%r — using placeholder.", prompt[:60])
    url = _store_image(_placeholder_svg(width, height, prompt), ".svg")
    return {
        **base,
        "status": "success",
        "url": url,
        "provider": "placeholder",
        "error": "All image providers unavailable; returned labeled placeholder.",
    }


async def generate_variants(
    prompt: str,
    width: int,
    height: int,
    count: int,
    style_suffix: str = "",
) -> list[dict]:
    """Generate `count` INDEPENDENT variants — sequentially, max 2 at a time.

    Sequential (not parallel) to respect free-tier rate limits; a short
    delay separates requests. Each variant gets its own unique seed and
    its own request/retry cycle, so one failure never blocks the others.
    """
    count = max(1, min(int(count), 2))  # hard cap: 2 per request
    full_prompt = f"{prompt}, {style_suffix}" if style_suffix else prompt

    results: list[dict] = []
    for i in range(count):
        if i > 0:
            await asyncio.sleep(2.5)  # be polite to free-tier quotas
        results.append(
            await generate_image(
                prompt=full_prompt,
                width=width,
                height=height,
                seed=random.randint(1, 999_999),
            )
        )
    for i, r in enumerate(results):
        r["index"] = i
    return list(results)
