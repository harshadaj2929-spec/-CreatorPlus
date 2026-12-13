"""
backend/services/llm.py
------------------------
LLM provider abstraction for CreatorPulse AI v2.

Provider selection priority
~~~~~~~~~~~~~~~~~~~~~~~~~~~
1. **Groq** – used when ``GROQ_API_KEY`` is set (and ``LLM_PROVIDER`` is not
   ``"mock"``).  Calls the Groq OpenAI-compatible endpoint via
   :mod:`httpx`.
2. **Gemini Flash** – fallback when Groq is unavailable or raises an
   exception.  Uses the ``google-generativeai`` SDK.
3. **Mock** – always-available last resort that returns a labelled placeholder
   string.  Also forced when ``LLM_PROVIDER="mock"``.

Environment variables
~~~~~~~~~~~~~~~~~~~~~
``GROQ_API_KEY``
    Secret key for the Groq API.
``GEMINI_API_KEY``
    API key for the Google Generative AI service.
``LLM_PROVIDER``
    Optional override.  Set to ``"mock"`` to bypass real API calls (useful
    for local development without credentials).

Usage
~~~~~
::

    import asyncio
    from backend.services.llm import complete, get_active_provider

    result = asyncio.run(complete("Write a haiku about the sea."))
    print(result)
    print(get_active_provider())
"""

from __future__ import annotations

import asyncio
import logging
import os
from typing import TYPE_CHECKING

import httpx

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_GROQ_ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"
_GROQ_DEFAULT_MODEL = os.environ.get("LLM_MODEL", "").strip() or "openai/gpt-oss-120b"
# Tried in order when the requested model is retired / unavailable (404).
_GROQ_FALLBACK_MODELS = ["openai/gpt-oss-120b", "qwen/qwen3.8-27b", "openai/gpt-oss-20b"]

_GEMINI_DEFAULT_MODEL = "gemini-3.1-flash-lite"
# Current-generation Gemini models tried via the REST API (the
# google-generativeai SDK is deprecated and rejects newer model names).
_GEMINI_FALLBACK_MODELS = [
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash-lite",
    "gemini-flash-lite-latest",
]

_RATE_LIMIT_STATUS = 429
_RETRY_DELAY_SECONDS = 2.0

# Tracks which provider actually produced the last completion, so callers
# can badge mock-fallback output accurately.
_LAST_PROVIDER = "mock"


def get_last_provider() -> str:
    """Return the provider that produced the most recent completion."""
    return _LAST_PROVIDER


# ---------------------------------------------------------------------------
# Provider detection
# ---------------------------------------------------------------------------


def get_active_provider() -> str:
    """Return the name of the provider that :func:`complete` will use.

    Returns
    -------
    str
        One of ``"groq"``, ``"gemini"``, or ``"mock"``.
    """
    forced = os.environ.get("LLM_PROVIDER", "").strip().lower()
    if forced == "mock":
        return "mock"
    if os.environ.get("GROQ_API_KEY", "").strip():
        return "groq"
    if os.environ.get("GEMINI_API_KEY", "").strip():
        return "gemini"
    return "mock"


# ---------------------------------------------------------------------------
# Provider implementations
# ---------------------------------------------------------------------------


async def _complete_groq(
    prompt: str,
    system: str,
    model: str,
    max_tokens: int,
    temperature: float,
) -> str:
    """Call the Groq chat-completions endpoint.

    Parameters
    ----------
    prompt:
        The user message.
    system:
        Optional system message; omitted from the request when empty.
    model:
        Groq model identifier.  Defaults to :data:`_GROQ_DEFAULT_MODEL`.
    max_tokens:
        Maximum tokens to generate.
    temperature:
        Sampling temperature (0.0–2.0).

    Returns
    -------
    str
        The assistant's reply text.

    Raises
    ------
    httpx.HTTPStatusError
        On non-2xx responses (after one retry on 429).
    Exception
        Any network or parsing error propagates to the caller.
    """
    api_key = os.environ["GROQ_API_KEY"]
    effective_model = model if model != "auto" else _GROQ_DEFAULT_MODEL
    candidates = [effective_model] + [
        m for m in _GROQ_FALLBACK_MODELS if m != effective_model
    ]

    messages: list[dict] = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    last_exc: Exception | None = None
    async with httpx.AsyncClient(timeout=60.0) as client:
        for candidate in candidates:
            payload = {
                "model": candidate,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
            }
            try:
                for attempt in range(2):  # 0 = first try, 1 = single retry on 429
                    response = await client.post(_GROQ_ENDPOINT, json=payload, headers=headers)

                    if response.status_code == _RATE_LIMIT_STATUS and attempt == 0:
                        logger.warning(
                            "Groq rate-limited (429) – retrying in %.0fs.", _RETRY_DELAY_SECONDS
                        )
                        await asyncio.sleep(_RETRY_DELAY_SECONDS)
                        continue

                    response.raise_for_status()
                    data = response.json()
                    return data["choices"][0]["message"]["content"]
            except httpx.HTTPStatusError as exc:
                last_exc = exc
                # Model missing/decommissioned → try next candidate model
                if exc.response.status_code == 404:
                    logger.warning("Groq model %r unavailable (404); trying fallback.", candidate)
                    continue
                raise
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                break  # network errors — don't burn through model list

    if last_exc:
        raise last_exc
    raise RuntimeError("Groq request failed.")


async def _complete_gemini(
    prompt: str,
    system: str,
    model: str,
    max_tokens: int,
    temperature: float,
) -> str:
    """Call the Gemini generateContent REST endpoint.

    Uses ``https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent``
    directly (the ``google-generativeai`` SDK is deprecated).  Newer "AQ."
    style API keys work with the ``key`` query parameter.
    """
    api_key = os.environ["GEMINI_API_KEY"]
    effective_model = model if model != "auto" else _GEMINI_DEFAULT_MODEL
    candidates = [effective_model] + [
        m for m in _GEMINI_FALLBACK_MODELS if m != effective_model
    ]

    full_prompt = f"{system}\n\n{prompt}".strip() if system else prompt
    payload = {
        "contents": [{"parts": [{"text": full_prompt}]}],
        "generationConfig": {
            "maxOutputTokens": max_tokens,
            "temperature": temperature,
        },
    }

    last_exc: Exception | None = None
    async with httpx.AsyncClient(timeout=90.0) as client:
        for candidate in candidates:
            try:
                resp = await client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{candidate}:generateContent",
                    params={"key": api_key},
                    json=payload,
                )
                if resp.status_code in (404, 429, 500, 502, 503):
                    last_exc = httpx.HTTPStatusError(
                        f"Gemini {candidate} status {resp.status_code}",
                        request=resp.request,
                        response=resp,
                    )
                    continue
                resp.raise_for_status()
                data = resp.json()
                parts = data["candidates"][0]["content"]["parts"]
                # Skip thought/reasoning parts on thinking models
                text = "".join(
                    p.get("text", "") for p in parts if not p.get("thought")
                )
                return text
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                continue

    if last_exc:
        raise last_exc
    raise RuntimeError("Gemini request failed.")


def _complete_mock(prompt: str, system: str) -> str:
    """Return a mock response — valid JSON when the prompt asks for JSON.

    When the prompt contains "Return ONLY valid JSON" or a JSON schema
    (from the agent retry logic), this function returns a structurally valid
    JSON object with placeholder data so that Pydantic validation succeeds
    during development and testing.
    """
    import json as _json

    # Detect whether the caller expects structured JSON
    lower_prompt = (prompt + " " + system).lower()
    expects_json = "return only valid json" in lower_prompt or '"properties"' in lower_prompt

    if expects_json:
        # Try to extract the schema from the prompt to generate matching keys
        mock_data = _build_mock_json(prompt)
        return _json.dumps(mock_data)

    snippet = prompt[:120].replace("\n", " ")
    return (
        f"[MOCK LLM] This is a placeholder response from the mock provider. "
        f"Real LLM credentials are not configured.\n"
        f"System: {system!r}\n"
        f"Prompt snippet: {snippet!r}"
    )


def _build_mock_json(prompt: str) -> dict:
    """Build a plausible mock JSON object from known agent schemas."""
    import json as _json

    p = prompt.lower()

    # Writer agent
    if "titles" in p and "hook" in p and "script_body" in p:
        return {
            "titles": ["Mock Title 1", "Mock Title 2", "Mock Title 3"],
            "hook": "This is a mock hook that grabs attention.",
            "script_body": "This is mock script body content for testing purposes.",
            "cta": "Subscribe and hit the bell!",
            "hashtags": ["#mock", "#test", "#content", "#creator", "#ai"],
            "captions": {
                "youtube": "Mock YouTube caption",
                "instagram": "Mock IG caption",
                "linkedin": "Mock LinkedIn caption",
                "twitter": "Mock tweet caption",
            },
            "ab_variants": [
                {"title": "Variant A", "hook": "Hook A", "thumbnail_angle": "close-up"},
                {"title": "Variant B", "hook": "Hook B", "thumbnail_angle": "wide-shot"},
                {"title": "Variant C", "hook": "Hook C", "thumbnail_angle": "action"},
            ],
        }

    # Critic agent
    if "overall_score" in p and "hook_score" in p:
        return {
            "overall_score": 78,
            "hook_score": 80,
            "clarity_score": 75,
            "brand_fit_score": 72,
            "platform_fit_score": 82,
            "passed": True,
            "feedback": "Solid content with room for minor improvements.",
            "suggestions": ["Sharpen the opening hook", "Add more specific data points"],
            "revised_titles": [],
            "revised_hook": "",
        }

    # Research agent
    if "trending_topics" in p and "viral_formats" in p:
        return {
            "trending_topics": ["Topic 1", "Topic 2", "Topic 3", "Topic 4", "Topic 5"],
            "viral_formats": ["Short-form video", "Carousel", "Thread"],
            "audience_pain_points": ["Pain point 1", "Pain point 2"],
            "recommended_angles": ["Angle 1", "Angle 2", "Angle 3"],
            "content_gaps": ["Gap 1", "Gap 2"],
            "sources_used": ["mock"],
            "raw_headlines": ["Mock headline 1", "Mock headline 2"],
        }

    # Strategy agent
    if "primary_angle" in p and "content_pillars" in p:
        return {
            "primary_angle": "Mock strategy angle for testing.",
            "hooks": ["Hook 1", "Hook 2", "Hook 3", "Hook 4", "Hook 5"],
            "content_pillars": ["Education", "Entertainment", "Community"],
            "calendar": [
                {"day": d, "topic": f"Day {d} topic", "format": "video", "platform": "youtube", "hook": f"Day {d} hook"}
                for d in range(1, 8)
            ],
            "target_emotion": "curiosity",
            "cta_options": ["Follow for more", "Save this post", "Share with a friend"],
            "recommended_formats": ["short-form video", "carousel", "long-form post"],
        }

    # Visual agent (image prompts)
    if "thumbnail_prompt" in p and "carousel_prompts" in p:
        return {
            "thumbnail_prompt": "A bold, eye-catching thumbnail with bright colours",
            "post_image_prompt": "A clean social media post graphic",
            "carousel_prompts": [
                "Slide 1 image description",
                "Slide 2 image description",
                "Slide 3 image description",
            ],
            "style_notes": "Bold style with high contrast",
        }

    # SEO agent
    if "primary_keywords" in p and "meta_description" in p:
        plat = {
            "title": "Mock SEO Title",
            "description": "Mock meta description for testing.",
            "hashtags": ["#mock", "#test"],
            "keywords": ["mock", "test"],
        }
        return {
            "primary_keywords": ["mock keyword 1", "mock keyword 2", "mock keyword 3"],
            "secondary_keywords": ["long tail mock", "supporting mock"],
            "search_titles": ["Mock Title A", "Mock Title B", "Mock Title C"],
            "meta_description": "Mock meta description under 160 chars for testing purposes.",
            "tags": ["mocktag", "testtag", "aitag"],
            "hashtags": {
                "youtube": ["#mock", "#test", "#ai"],
                "instagram": ["#mock", "#creator", "#content"],
                "linkedin": ["#mock", "#professional"],
                "twitter": ["#mock", "#ai"],
            },
            "alt_text": ["Mock alt text describing the thumbnail.", "Mock alt text for post image."],
            "chapter_suggestions": ["0:00 Intro", "1:00 Main point", "5:00 Deep dive", "8:00 CTA"],
            "platform_seo": {
                "youtube": plat,
                "instagram": plat,
                "linkedin": plat,
                "twitter": plat,
            },
        }

    # Publish agent
    if "final_score_readiness" in p and "asset_checklist" in p:
        return {
            "checklist": [
                "Verify titles and hooks are final",
                "Confirm thumbnails are downloaded",
                "Check captions and hashtags per platform",
                "Schedule posts at recommended times",
            ],
            "schedule": [
                {
                    "platform": "youtube",
                    "day_offset": 0,
                    "best_time_local": "Tue 18:00",
                    "caption_ready": True,
                    "notes": "Publish long-form first, then repurpose.",
                },
                {
                    "platform": "instagram",
                    "day_offset": 1,
                    "best_time_local": "Wed 12:00",
                    "caption_ready": True,
                    "notes": "Carousel or Reel follow-up.",
                },
                {
                    "platform": "linkedin",
                    "day_offset": 2,
                    "best_time_local": "Thu 09:00",
                    "caption_ready": True,
                    "notes": "Professional angle post.",
                },
                {
                    "platform": "twitter",
                    "day_offset": 0,
                    "best_time_local": "Mon 08:00",
                    "caption_ready": True,
                    "notes": "Thread on launch day.",
                },
            ],
            "asset_checklist": [
                "YouTube thumbnail (1280x720)",
                "Instagram post image (1080x1080)",
                "LinkedIn banner image (1200x627)",
                "X post image (1200x675)",
            ],
            "file_naming": {
                "thumbnail": "thumb_youtube_v1.png",
                "post_image": "post_instagram_v1.png",
                "carousel": "carousel_slide_{n}.png",
            },
            "disclosure_notes": [
                "Add #ad or paid-partnership label if content is sponsored.",
                "Disclose AI-generated imagery where platform policy requires it.",
            ],
            "repurpose_map": {
                "youtube": "youtube",
                "instagram": "instagram",
                "linkedin": "linkedin",
                "twitter": "twitter",
            },
            "final_score_readiness": 82,
        }

    # Repurpose agent
    if "youtube" in p and "instagram" in p and "linkedin" in p and "tiktok" in p:
        platform_mock = {
            "title": "Mock Platform Title",
            "body": "Mock body content adapted for this platform.",
            "hashtags": ["#mock", "#test"],
            "cta": "Follow for more!",
            "format_notes": "Standard format",
            "character_count": 42,
        }
        return {
            "youtube": platform_mock,
            "instagram": platform_mock,
            "linkedin": platform_mock,
            "twitter": platform_mock,
            "tiktok": platform_mock,
            "blog": platform_mock,
        }

    # Toolkit: Repurposing Engine
    if "instagram_reels" in p and "linkedin_posts" in p:
        reel = {
            "title": "Mock Reel Angle",
            "script": "Mock reel script: hook, three beats, CTA.",
            "caption": "Mock reel caption with hashtags.",
            "hashtags": ["#mock", "#reels", "#content"],
        }
        return {
            "instagram_reels": [reel, {**reel, "title": "Mock Reel Angle 2"}, {**reel, "title": "Mock Reel Angle 3"}],
            "linkedin_posts": [
                {"angle": "Story angle", "post": "Mock LinkedIn post 1."},
                {"angle": "Lesson angle", "post": "Mock LinkedIn post 2."},
            ],
            "x_posts": [
                "Mock X post 1 — punchy takeaway.",
                "Mock X post 2 — contrarian take.",
                "Mock X post 3 — quick tip.",
                "Mock X post 4 — story snippet.",
                "Mock X post 5 — question CTA.",
            ],
            "hooks": [f"Mock hook {i}" for i in range(1, 6)],
            "captions": {
                "instagram": "Mock IG caption #mock #content",
                "linkedin": "Mock LinkedIn caption.",
                "x": "Mock X caption.",
                "youtube": "Mock YouTube description.",
            },
            "thumbnail_text_ideas": ["Mock Idea 1", "Mock Idea 2", "Mock Idea 3", "Mock Idea 4", "Mock Idea 5"],
        }

    # Toolkit: Viral Hook Generator
    if "scroll-stopping hooks" in p:
        return {"hooks": [f"Mock viral hook #{i} about the topic" for i in range(1, 11)]}

    # Toolkit: Caption & Hashtag Generator
    if "social captions" in p and '"captions"' in p:
        return {
            "captions": [
                "Mock caption variant 1 with emojis 🚀",
                "Mock caption variant 2, story-driven",
                "Mock caption variant 3, question-led",
            ],
            "hashtags": ["#mock", "#creator", "#content", "#growth", "#ai", "#tips", "#reels", "#buildinpublic"],
            "cta": "Save this for later and follow for more!",
        }

    # Toolkit: SEO & Title Optimizer
    if "seo-optimised packaging" in p:
        return {
            "titles": [f"Mock SEO Title {i} — keyword rich and clickable" for i in range(1, 6)],
            "description": "Mock meta description under 160 chars, keyword-rich, with a clear value proposition.",
            "tags": ["mocktag", "testtag", "aitag", "contenttag", "creatortag"],
            "keywords": ["mock keyword", "primary keyword", "secondary keyword", "long tail keyword", "niche keyword"],
        }

    # Toolkit: AI Content Planner
    if "content plan" in p and '"items"' in p:
        items = []
        plats = ["instagram", "youtube", "linkedin", "x"]
        ctypes = ["Reel", "post", "thread", "video", "carousel"]
        for i in range(1, 13):
            items.append({
                "date": f"2026-12-{(i - 1) % 28 + 1:02d}",
                "platform": plats[i % 4],
                "content_type": ctypes[i % 5],
                "title": f"Mock plan item {i}",
                "idea": f"Mock content idea number {i} for the niche.",
                "hook": f"Mock hook {i} that stops the scroll.",
                "caption": f"Mock caption for item {i} with a clear CTA.",
                "hashtags": ["#mock", "#planner", "#content", f"#idea{i}"],
            })
        return {"items": items}

    # Generic fallback
    return {"result": "mock response", "status": "ok"}


async def complete_with_gemini(
    prompt: str,
    system: str = "",
    model: str = "auto",
    max_tokens: int = 1200,
    temperature: float = 0.4,
) -> str:
    """Generate a completion using Gemini only (no Groq fallback)."""
    return await _complete_gemini(prompt, system, model, max_tokens, temperature)


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------


async def complete(
    prompt: str,
    system: str = "",
    model: str = "auto",
    max_tokens: int = 2048,
    temperature: float = 0.7,
) -> str:
    """Generate a completion using the highest-priority available LLM provider.

    Provider selection order:

    1. **Mock** – when ``LLM_PROVIDER=="mock"`` or no API keys are set.
    2. **Groq** – when ``GROQ_API_KEY`` is present.
    3. **Gemini Flash** – fallback when Groq fails or its key is absent.

    Parameters
    ----------
    prompt:
        The user-facing prompt / query.
    system:
        Optional system-level instruction for the model.
    model:
        Model identifier or ``"auto"`` to let the provider choose its default.
    max_tokens:
        Maximum number of tokens in the generated response.
    temperature:
        Sampling temperature; higher values produce more varied output.

    Returns
    -------
    str
        The model's text response.

    Examples
    --------
    ::

        result = await complete(
            prompt="Summarise the key points of the attached document.",
            system="You are a professional content strategist.",
        )
    """
    global _LAST_PROVIDER
    forced = os.environ.get("LLM_PROVIDER", "").strip().lower()

    if forced == "mock":
        logger.info("LLM provider: mock (forced by LLM_PROVIDER env var).")
        _LAST_PROVIDER = "mock"
        return _complete_mock(prompt, system)

    # Honour LLM_MODEL env override when caller passes "auto"
    if model == "auto":
        model = os.environ.get("LLM_MODEL", "").strip() or "auto"

    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()

    # --- Try Groq ---
    if groq_key:
        try:
            result = await _complete_groq(prompt, system, model, max_tokens, temperature)
            logger.info("LLM provider used: groq.")
            _LAST_PROVIDER = "groq"
            return result
        except Exception as exc:  # noqa: BLE001
            logger.warning("Groq failed (%s); falling back to Gemini.", exc)

    # --- Try Gemini ---
    if gemini_key:
        try:
            result = await _complete_gemini(
                prompt, system, model, max_tokens, temperature
            )
            logger.info("LLM provider used: gemini.")
            _LAST_PROVIDER = "gemini"
            return result
        except Exception as exc:  # noqa: BLE001
            logger.warning("Gemini failed (%s); falling back to mock.", exc)

    # --- Mock fallback ---
    logger.info("LLM provider used: mock (all real providers unavailable).")
    _LAST_PROVIDER = "mock"
    return _complete_mock(prompt, system)
