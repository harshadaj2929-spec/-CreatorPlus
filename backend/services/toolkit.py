"""
backend/services/toolkit.py
-----------------------------
Shared structured-generation service for the Creator Toolkit tools.

One place for:
- Prompt templates per tool
- JSON-structured LLM output with validation + one automatic retry
- Consistent error handling and provider reporting (Groq → Gemini → mock)
"""

from __future__ import annotations

import json
import logging
from typing import Type

from pydantic import BaseModel

from backend.services import llm as llm_service
from backend.services.agents.base import _strip_code_fences

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Structured call helper
# ---------------------------------------------------------------------------


async def structured_call(
    prompt: str,
    system: str,
    response_model: Type[BaseModel],
    max_tokens: int = 2048,
) -> tuple[BaseModel, int, str]:
    """Call the LLM and validate JSON output against *response_model*.

    On malformed JSON / schema mismatch, appends the schema and retries once.
    Returns ``(instance, tokens_approx, provider)``.
    """
    response_text = await llm_service.complete(prompt=prompt, system=system, max_tokens=max_tokens)
    tokens = len(response_text) // 4
    provider = llm_service.get_last_provider()

    for attempt in range(2):
        try:
            cleaned = _strip_code_fences(response_text)
            parsed = json.loads(cleaned)
            return response_model.model_validate(parsed), tokens, provider
        except Exception as exc:  # noqa: BLE001
            if attempt == 1:
                raise ValueError(
                    f"LLM returned invalid JSON after retry: {exc}. "
                    f"Raw (first 300 chars): {response_text[:300]!r}"
                ) from exc
            schema_str = json.dumps(response_model.model_json_schema(), indent=2)
            prompt = prompt + (
                f"\n\nReturn ONLY valid JSON matching this schema:\n{schema_str}"
            )
            response_text = await llm_service.complete(prompt=prompt, system=system, max_tokens=max_tokens)
            tokens += len(response_text) // 4
            provider = llm_service.get_last_provider()

    raise RuntimeError("structured_call: unreachable")


# ---------------------------------------------------------------------------
# Output schemas
# ---------------------------------------------------------------------------


class ReelScript(BaseModel):
    title: str
    script: str
    caption: str
    hashtags: list[str]


class LinkedInPost(BaseModel):
    angle: str
    post: str


class RepurposeOutput(BaseModel):
    instagram_reels: list[ReelScript]          # exactly 3
    linkedin_posts: list[LinkedInPost]         # exactly 2
    x_posts: list[str]                         # exactly 5, each <= 280 chars
    hooks: list[str]                           # exactly 5
    captions: dict[str, str]                   # platform -> caption
    thumbnail_text_ideas: list[str]            # 5-8 short text ideas


class HooksOutput(BaseModel):
    hooks: list[str]                           # exactly 10


class CaptionsOutput(BaseModel):
    captions: list[str]                        # 3 caption variants
    hashtags: list[str]
    cta: str


class SEOOutput(BaseModel):
    titles: list[str]                          # 5 searchable titles
    description: str
    tags: list[str]
    keywords: list[str]


class PlannerItem(BaseModel):
    date: str                                  # ISO date YYYY-MM-DD
    platform: str                              # instagram | youtube | linkedin | x
    content_type: str                          # Reel | post | thread | video | carousel
    title: str
    idea: str                                  # one-line content idea
    hook: str
    caption: str
    hashtags: list[str]                        # 3-5 hashtags


class PlannerOutput(BaseModel):
    items: list[PlannerItem]                   # max 28, spread across days/platforms


# ---------------------------------------------------------------------------
# Prompt builders
# ---------------------------------------------------------------------------

_TONE_GUIDE = (
    "casual: relaxed, conversational, emoji-friendly\n"
    "professional: polished, credible, minimal hype\n"
    "funny: witty, playful, meme-aware but never offensive\n"
    "inspirational: uplifting, story-driven, action-oriented"
)


def build_repurpose_prompt(text: str) -> tuple[str, str]:
    system = (
        "You are an elite content repurposing strategist. You transform one "
        "long-form piece into platform-native content for Instagram Reels, "
        "LinkedIn, and X. Every output must be genuinely adapted to the "
        "platform's format, length and audience — never a copy-paste.\n\n"
        "RULES:\n"
        "- Instagram Reel scripts: hook in first 2 seconds, ~30-45s read time.\n"
        "- LinkedIn posts: story-driven, no hashtag spam (3-5 max inside post body if any).\n"
        "- X posts: punchy, each under 280 characters.\n"
        "- IMPORTANT: Return ONLY valid JSON matching the schema. No commentary."
    )
    prompt = (
        f"Repurpose the following content into the requested formats.\n\n"
        f"--- SOURCE CONTENT ---\n{text[:6000]}\n--- END ---\n\n"
        "Produce exactly:\n"
        "- instagram_reels: 3 objects {title, script, caption, hashtags}\n"
        "- linkedin_posts: 2 objects {angle, post}\n"
        "- x_posts: 5 standalone posts (strings, <=280 chars each)\n"
        "- hooks: 5 curiosity-driven hooks usable anywhere\n"
        "- captions: object with keys instagram, linkedin, x, youtube — platform captions with hashtags\n"
        "- thumbnail_text_ideas: 5-8 very short (2-6 word) thumbnail text ideas"
    )
    return prompt, system


def build_hooks_prompt(topic: str, platform: str, tone: str) -> tuple[str, str]:
    system = (
        "You are a viral hook writer for short-form video and social posts. "
        "Hooks must create open loops, challenge assumptions, or promise a "
        "specific payoff — never clickbait that the content can't deliver.\n\n"
        "IMPORTANT: Return ONLY valid JSON matching the schema. No commentary."
    )
    prompt = (
        f"Write 10 scroll-stopping hooks about: {topic}\n"
        f"Platform: {platform}\n"
        f"Tone: {tone}\n\n"
        "Each hook should work as the first line of a Reel, Short or YouTube "
        "intro. Vary the formula (question, bold claim, story drop, list tease, "
        "contrarian take). Return JSON: {\"hooks\": [10 strings]}"
    )
    return prompt, system


def build_captions_prompt(topic: str, platform: str, tone: str) -> tuple[str, str]:
    system = (
        "You are a platform-native social caption writer. Captions must fit "
        "the platform's conventions (Instagram: emoji + line breaks + hashtags; "
        "LinkedIn: professional, minimal hashtags; X: concise, punchy; "
        "YouTube: description-style with keywords).\n\n"
        "IMPORTANT: Return ONLY valid JSON matching the schema. No commentary."
    )
    prompt = (
        f"Write social captions for: {topic}\n"
        f"Platform: {platform}\n"
        f"Tone guide:\n{_TONE_GUIDE}\nChosen tone: {tone}\n\n"
        "Return JSON with:\n"
        "- captions: 3 distinct caption variants\n"
        "- hashtags: 8-12 relevant hashtags (platform-appropriate count)\n"
        "- cta: one strong call to action"
    )
    return prompt, system


def build_seo_prompt(topic: str, platform: str) -> tuple[str, str]:
    system = (
        "You are an SEO specialist for creator content. Optimise for both "
        "search engines and platform recommendation algorithms. Titles must be "
        "click-worthy AND keyword-rich; stay within platform title limits "
        "(YouTube <= 70 chars, LinkedIn <= 150, X <= 100).\n\n"
        "IMPORTANT: Return ONLY valid JSON matching the schema. No commentary."
    )
    prompt = (
        f"Create SEO-optimised packaging for: {topic}\n"
        f"Primary platform: {platform}\n\n"
        "Return JSON with:\n"
        "- titles: 5 searchable title variants (platform-appropriate length)\n"
        "- description: meta description <= 160 chars, keyword-rich\n"
        "- tags: 10-15 lowercase search tags (no #)\n"
        "- keywords: 5-8 primary + secondary keywords"
    )
    return prompt, system


def build_planner_prompt(
    niche: str,
    audience: str,
    goal: str,
    platforms: list[str],
    posts_per_week: int,
    weeks: int,
    tone: str,
    start_date: str,
) -> tuple[str, str]:
    system = (
        "You are a social media content strategist. You build realistic, "
        "varied content calendars that mix formats and platforms without "
        "repeating ideas. Every item must be platform-native and genuinely "
        "useful to the stated audience.\n\n"
        "RULES:\n"
        "- Spread items across the requested weeks and platforms evenly.\n"
        "- Mix content types (Reel, post, thread, video, carousel).\n"
        "- Dates must be valid ISO dates (YYYY-MM-DD) starting from the "
        "provided start date, one item per planned slot.\n"
        "- Hashtags: 3-5 per item, platform-appropriate.\n"
        "- IMPORTANT: Return ONLY valid JSON matching the schema. No commentary."
    )
    total = posts_per_week * weeks
    prompt = (
        f"Create a {weeks}-week content plan ({total} posts total, "
        f"{posts_per_week} posts/week) for the niche: {niche}\n"
        f"Target audience: {audience}\n"
        f"Goal: {goal}\n"
        f"Platforms (rotate across them): {', '.join(platforms)}\n"
        f"Tone: {tone}\n"
        f"Start date: {start_date}\n\n"
        f"Return JSON: {{\"items\": [ ... ]}} with exactly {min(total, 28)} items. "
        "Each item: {date, platform, content_type, title, idea, hook, caption, "
        "hashtags[3-5]}. Vary hooks, angles and content types — no two items "
        "should teach the same thing."
    )
    return prompt, system


# Registry used by the router
TOOLS = {
    "repurpose": {
        "model": RepurposeOutput,
        "build": build_repurpose_prompt,
        "max_input": 6000,
    },
    "hooks": {
        "model": HooksOutput,
        "build": build_hooks_prompt,
        "max_input": 500,
    },
    "captions": {
        "model": CaptionsOutput,
        "build": build_captions_prompt,
        "max_input": 500,
    },
    "seo": {
        "model": SEOOutput,
        "build": build_seo_prompt,
        "max_input": 500,
    },
    "planner": {
        "model": PlannerOutput,
        "build": build_planner_prompt,
        "max_input": 500,
        "max_tokens": 6000,
    },
}
