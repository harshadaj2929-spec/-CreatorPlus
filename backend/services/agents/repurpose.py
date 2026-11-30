"""
backend/services/agents/repurpose.py
--------------------------------------
Repurpose Agent — adapts one piece of content for every major platform.
"""

from __future__ import annotations

import logging

from pydantic import BaseModel, Field

from backend.services.agents.base import BaseAgent, AgentOutput

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Output schema
# ---------------------------------------------------------------------------


class PlatformContent(BaseModel):
    title: str
    body: str
    hashtags: list[str]
    cta: str
    format_notes: str
    character_count: int = 0


class RepurposeOutput(BaseModel):
    youtube: PlatformContent
    instagram: PlatformContent
    linkedin: PlatformContent
    twitter: PlatformContent
    tiktok: PlatformContent
    blog: PlatformContent


# ---------------------------------------------------------------------------
# Agent
# ---------------------------------------------------------------------------


class RepurposeAgent(BaseAgent):
    name = "repurpose"
    system_prompt = (
        "You are an expert at adapting content across platforms. Each platform "
        "has its own tone, format constraints, and audience expectations:\n"
        "- YouTube: SEO title, timestamps, description with keywords\n"
        "- Instagram: visual-first captions, carousel or Reel scripts, emoji-rich\n"
        "- LinkedIn: professional, thought-leadership, no hashtag spam (3-5 max)\n"
        "- Twitter/X: punchy thread format, numbered tweets, max 280 chars each\n"
        "- TikTok: short hook-driven script, trending references, casual tone\n"
        "- Blog: SEO-optimised long-form with H2/H3 headers, meta description\n\n"
        "For each platform, calculate character_count of the body text.\n\n"
        "IMPORTANT: Return ONLY valid JSON matching the schema. No commentary."
    )

    async def run(self, context: dict) -> AgentOutput:
        writer_output: dict = context.get("writer_output") or {}
        niche: str = context.get("niche", "general")
        language: str = context.get("language", "English")
        brand_profile: dict = context.get("brand_profile") or {}

        parts: list[str] = [
            f"Repurpose the following content for ALL platforms.",
            f"Niche: {niche}",
            f"Language: {language}",
        ]

        if brand_profile.get("tone"):
            parts.append(f"Brand tone: {brand_profile['tone']}")

        parts.append("\n--- ORIGINAL CONTENT ---")
        if writer_output.get("titles"):
            parts.append("Titles: " + " | ".join(writer_output["titles"]))
        if writer_output.get("hook"):
            parts.append(f"Hook: {writer_output['hook']}")
        if writer_output.get("script_body"):
            parts.append(f"Body:\n{writer_output['script_body']}")
        if writer_output.get("cta"):
            parts.append(f"CTA: {writer_output['cta']}")
        if writer_output.get("hashtags"):
            parts.append("Hashtags: " + ", ".join(writer_output["hashtags"]))
        parts.append("--- END ORIGINAL ---\n")

        parts.append(
            "Adapt this content for each platform:\n"
            "- youtube: SEO title, full description with timestamps, keywords\n"
            "- instagram: carousel captions OR reel script, visual-first\n"
            "- linkedin: professional thought-leadership post\n"
            "- twitter: thread format (numbered tweets, each ≤280 chars)\n"
            "- tiktok: short hook-driven script with trending elements\n"
            "- blog: SEO long-form with headers and meta description\n\n"
            "For each, provide: title, body, hashtags, cta, format_notes, character_count."
        )

        prompt = "\n".join(parts)

        try:
            result, tokens, provider = await self._llm_call_with_retry(
                prompt=prompt,
                response_model=RepurposeOutput,
            )
            return AgentOutput(
                agent=self.name,
                status="done",
                data=result.model_dump(),
                tokens_used=tokens,
                provider=provider,
            )
        except Exception as exc:
            logger.error("RepurposeAgent failed: %s", exc)
            return AgentOutput(
                agent=self.name,
                status="error",
                data={"error": str(exc)},
            )
