"""
backend/routers/brand.py
--------------------------
Brand Voice profile — read/write endpoints.
Stores tone, voice description, and sample posts.
Data goes to Supabase when configured; falls back to in-memory for demo.
"""

from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from backend.services import db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/brand", tags=["brand"])

# In-memory fallback when Supabase is not configured
_memory_profiles: dict[str, dict] = {}


class BrandProfilePayload(BaseModel):
    brand_name: str = Field(default="", max_length=100)
    tone: str = Field(default="", max_length=200)
    voice_description: str = Field(default="", max_length=1000)
    sample_posts: list[str] = Field(default_factory=list, max_length=10)
    target_audience: str = Field(default="", max_length=300)
    avoid_words: list[str] = Field(default_factory=list, max_length=20)


@router.get("/profile")
async def get_brand_profile(request: Request):
    user_id = request.headers.get("X-User-ID", "anonymous")

    # Try Supabase first
    profile = db.get_brand_profile(user_id)
    if profile:
        return {"profile": profile, "source": "database"}

    # Fallback to memory
    mem = _memory_profiles.get(user_id)
    if mem:
        return {"profile": mem, "source": "memory"}

    return {"profile": None, "source": "none"}


@router.put("/profile")
async def save_brand_profile(body: BrandProfilePayload, request: Request):
    user_id = request.headers.get("X-User-ID", "anonymous")
    data = body.model_dump()

    # Try Supabase
    result = db.upsert_brand_profile(user_id, data)
    if result:
        return {"profile": result, "source": "database", "saved": True}

    # Fallback to memory
    _memory_profiles[user_id] = {**data, "user_id": user_id}
    logger.info("Brand profile saved in-memory for user %s (Supabase unavailable)", user_id)
    return {"profile": _memory_profiles[user_id], "source": "memory", "saved": True}
