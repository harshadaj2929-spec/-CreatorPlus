"""
backend/routers/agents.py
---------------------------
SSE streaming endpoint for the multi-agent pipeline.
"""

from __future__ import annotations

import json
import logging
import re
import time
import asyncio
from typing import Optional

from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from backend.services.agents.orchestrator import run_pipeline
from backend.services.llm import get_active_provider

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/agents", tags=["agents"])


# ---------------------------------------------------------------------------
# Request model
# ---------------------------------------------------------------------------


class AgentRunRequest(BaseModel):
    niche: str = Field(..., min_length=1, max_length=200)
    platform: str = Field(default="youtube")
    language: str = Field(default="English")
    brief: str = Field(default="", max_length=2000)
    style_preset: str = Field(default="bold")
    threshold: int = Field(default=65, ge=0, le=100)
    project_id: Optional[str] = None


# ---------------------------------------------------------------------------
# Prompt-injection guard
# ---------------------------------------------------------------------------

_INJECTION_PATTERNS = [
    r"ignore\s+(all\s+|any\s+)?(previous\s+|prior\s+|above\s+)?instructions",
    r"disregard\s+(all\s+|any\s+)?(previous\s+|prior\s+|above\s+)?instructions",
    r"you\s+are\s+now",
    r"system\s+prompt",
    r"<\/?\w+[^>]*>",  # HTML tags
    r"\{\{.*\}\}",      # template injections
]


def _sanitize_input(text: str) -> str:
    """Strip common prompt-injection patterns from user text."""
    cleaned = text
    for pattern in _INJECTION_PATTERNS:
        cleaned = re.sub(pattern, "[FILTERED]", cleaned, flags=re.IGNORECASE)
    return cleaned.strip()


# ---------------------------------------------------------------------------
# In-memory rate limiter
# ---------------------------------------------------------------------------

_rate_limits: dict[str, list[float]] = {}
MAX_RUNS_PER_HOUR = 10


def _check_rate_limit(user_id: str) -> bool:
    """Return True if the user is within the rate limit."""
    now = time.time()
    window = now - 3600
    timestamps = _rate_limits.get(user_id, [])
    timestamps = [t for t in timestamps if t > window]
    _rate_limits[user_id] = timestamps
    return len(timestamps) < MAX_RUNS_PER_HOUR


def _record_request(user_id: str) -> None:
    """Record a new request timestamp."""
    _rate_limits.setdefault(user_id, []).append(time.time())


# ---------------------------------------------------------------------------
# SSE endpoint
# ---------------------------------------------------------------------------


@router.post("/run")
async def run_agents(body: AgentRunRequest, request: Request):
    """Stream the agent pipeline results as Server-Sent Events."""
    user_id = request.headers.get("X-User-ID", "anonymous")

    if not _check_rate_limit(user_id):
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded. Max {MAX_RUNS_PER_HOUR} runs per hour.",
        )

    _record_request(user_id)

    # Sanitize user inputs
    sanitized_niche = _sanitize_input(body.niche)
    sanitized_brief = _sanitize_input(body.brief)

    context = {
        "user_id": user_id,
        "niche": sanitized_niche,
        "platform": body.platform,
        "language": body.language,
        "brief": sanitized_brief,
        "style_preset": body.style_preset,
        "threshold": body.threshold,
        "project_id": body.project_id,
    }

    async def event_stream():
        heartbeat_running = True

        async def heartbeat():
            """Send a heartbeat comment every 15 seconds."""
            while heartbeat_running:
                await asyncio.sleep(15)
                if heartbeat_running:
                    yield_data = json.dumps({"event": "heartbeat", "timestamp": time.time()})
                    # Can't yield from nested coroutine; handled in main loop

        try:
            async for event_data in run_pipeline(context):
                yield f"data: {event_data}\n\n"
        except Exception as exc:
            logger.error("Pipeline stream error: %s", exc)
            error_event = json.dumps({
                "event": "run_error",
                "error": str(exc),
                "timestamp": time.time(),
            })
            yield f"data: {error_event}\n\n"
        finally:
            heartbeat_running = False
            yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
            "Access-Control-Allow-Origin": "*",
        },
    )


@router.get("/status")
async def agent_status():
    """Return the current LLM provider status."""
    return {
        "available": True,
        "provider": get_active_provider(),
    }
