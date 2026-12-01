"""
backend/routers/toolkit.py
----------------------------
Creator Toolkit endpoints — one router, one structured-JSON LLM helper.

POST /api/toolkit/{tool}  where tool ∈ repurpose | hooks | captions | seo

Every response includes ``provider`` so the UI can badge mock-fallback output.
"""

from __future__ import annotations

import logging
import re
import time
from typing import Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from backend.services import toolkit as toolkit_service
from backend.services.llm import get_active_provider

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/toolkit", tags=["toolkit"])


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------


class ToolkitRequest(BaseModel):
    text: str = Field(default="", max_length=8000)
    topic: str = Field(default="", max_length=500)
    platform: str = Field(default="instagram")
    tone: str = Field(default="casual")
    # Planner-specific fields
    audience: str = Field(default="general audience", max_length=300)
    goal: str = Field(default="grow followers", max_length=120)
    platforms: list[str] = Field(default_factory=lambda: ["instagram", "youtube"])
    posts_per_week: int = Field(default=4, ge=3, le=7)
    weeks: int = Field(default=2)
    start_date: Optional[str] = Field(default=None, max_length=10)


# ---------------------------------------------------------------------------
# Prompt-injection guard (same patterns as agents router)
# ---------------------------------------------------------------------------

_INJECTION_PATTERNS = [
    r"ignore\s+(all\s+|any\s+)?(previous\s+|prior\s+|above\s+)?instructions",
    r"disregard\s+(all\s+|any\s+)?(previous\s+|prior\s+|above\s+)?instructions",
    r"you\s+are\s+now",
    r"system\s+prompt",
    r"<\/?\w+[^>]*>",
    r"\{\{.*\}\}",
]


def _sanitize(text: str) -> str:
    cleaned = text
    for pattern in _INJECTION_PATTERNS:
        cleaned = re.sub(pattern, "[FILTERED]", cleaned, flags=re.IGNORECASE)
    return cleaned.strip()


# ---------------------------------------------------------------------------
# Rate limiter (per IP, shared across toolkit endpoints)
# ---------------------------------------------------------------------------

_rate_buckets: dict[str, list[float]] = {}
MAX_REQUESTS_PER_MINUTE = 20


def _check_rate_limit(client_ip: str) -> None:
    now = time.time()
    window = now - 60
    hits = [t for t in _rate_buckets.get(client_ip, []) if t > window]
    if len(hits) >= MAX_REQUESTS_PER_MINUTE:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Please wait a minute and try again.",
        )
    hits.append(now)
    _rate_buckets[client_ip] = hits


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------


@router.post("/{tool}")
async def run_tool(tool: str, body: ToolkitRequest, request: Request):
    """Run a toolkit generator. Returns validated structured JSON + provider."""
    _check_rate_limit(request.client.host if request.client else "unknown")

    spec = toolkit_service.TOOLS.get(tool)
    if not spec:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown tool '{tool}'. Valid: {list(toolkit_service.TOOLS)}",
        )

    # Build prompt inputs per tool
    if tool == "repurpose":
        source = _sanitize(body.text)
        if len(source) < 50:
            raise HTTPException(
                status_code=422,
                detail="Please provide at least 50 characters of content to repurpose.",
            )
        prompt, system = spec["build"](source[: spec["max_input"]])
    elif tool in ("hooks", "captions", "seo"):
        topic = _sanitize(body.topic)
        if len(topic) < 3:
            raise HTTPException(
                status_code=422,
                detail="Please provide a topic (at least 3 characters).",
            )
        valid_platforms = {
            "youtube", "instagram", "twitter", "linkedin", "tiktok", "blog"
        }
        if body.platform not in valid_platforms:
            raise HTTPException(
                status_code=422,
                detail=f"Invalid platform '{body.platform}'. Valid: {sorted(valid_platforms)}",
            )
        platform = body.platform
        tone = body.tone if body.tone in {
            "casual", "professional", "funny", "inspirational", "bold", "educational"
        } else "casual"
        prompt, system = spec["build"](topic, platform, tone) if tool != "seo" else spec["build"](topic, platform)
    elif tool == "planner":
        niche = _sanitize(body.topic)
        if len(niche) < 3:
            raise HTTPException(
                status_code=422,
                detail="Please provide a niche/topic (at least 3 characters).",
            )
        valid_plats = {"instagram", "youtube", "linkedin", "x"}
        platforms = [p.lower() for p in body.platforms if p.lower() in valid_plats]
        if not platforms:
            raise HTTPException(
                status_code=422,
                detail=f"Select at least one platform. Valid: {sorted(valid_plats)}",
            )
        if body.weeks not in (2, 4):
            raise HTTPException(status_code=422, detail="Duration must be 2 or 4 weeks.")
        tone = body.tone if body.tone in {
            "casual", "professional", "funny", "inspirational", "bold", "educational"
        } else "casual"
        start = body.start_date or "today"
        prompt, system = spec["build"](
            niche, _sanitize(body.audience), _sanitize(body.goal),
            platforms, body.posts_per_week, body.weeks, tone, start,
        )
    else:  # pragma: no cover
        raise HTTPException(status_code=400, detail="Unsupported tool")

    try:
        result, tokens, provider = await toolkit_service.structured_call(
            prompt=prompt,
            system=system,
            response_model=spec["model"],
            max_tokens=spec.get("max_tokens", 2048),
        )
    except Exception as exc:
        logger.error("Toolkit tool '%s' failed: %s", tool, exc)
        raise HTTPException(status_code=502, detail=f"Generation failed: {exc}")

    return {
        "tool": tool,
        "provider": provider,
        "is_mock": provider == "mock",
        "tokens_approx": tokens,
        "result": result.model_dump(),
    }
