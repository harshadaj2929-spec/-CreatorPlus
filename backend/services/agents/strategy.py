"""
backend/services/agents/strategy.py
-------------------------------------
Strategy Agent — produces angles, hooks, pillars, and a 7-day calendar.
"""

from __future__ import annotations

import logging

from pydantic import BaseModel, Field

from backend.services.agents.base import BaseAgent, AgentOutput

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Output schema
# ---------------------------------------------------------------------------


class CalendarDay(BaseModel):
    day: int = Field(..., ge=1, le=7)
    topic: str
    format: str
    platform: str
    hook: str


class StrategyOutput(BaseModel):
    primary_angle: str
    hooks: list[str] = Field(..., min_length=3, max_length=7)
    content_pillars: list[str] = Field(..., min_length=3, max_length=5)
    calendar: list[CalendarDay] = Field(..., min_length=7, max_length=7)
    target_emotion: str
    cta_options: list[str] = Field(..., min_length=2, max_length=5)
    recommended_formats: list[str]


# ---------------------------------------------------------------------------
# Agent
# ---------------------------------------------------------------------------


class StrategyAgent(BaseAgent):
    name = "strategy"
    system_prompt = (
        "You are an expert content strategist who creates data-driven, "
        "audience-first content plans. You understand platform algorithms, "
        "content pillars, emotional triggers, and posting cadence.\n\n"
        "RULES:\n"
        "- If research data is provided, base your strategy on the real trends.\n"
        "- Always create a full 7-day calendar with varied formats.\n"
        "- Hooks should be specific and curiosity-driven, not generic.\n"
        "- IMPORTANT: Return ONLY valid JSON matching the schema. No commentary."
    )

    async def run(self, context: dict) -> AgentOutput:
        niche: str = context.get("niche", "general")
        platform: str = context.get("platform", "youtube")
        language: str = context.get("language", "English")
        research: dict = context.get("research") or {}
        brand_profile: dict = context.get("brand_profile") or {}

        parts: list[str] = [
            f"Create a content strategy for the niche: **{niche}**",
            f"Primary platform: {platform}",
            f"Language: {language}",
        ]

        if brand_profile.get("tone"):
            parts.append(f"Brand tone: {brand_profile['tone']}")

        if research:
            parts.append("\n--- RESEARCH DATA ---")
            if research.get("trending_topics"):
                parts.append("Trending topics: " + ", ".join(research["trending_topics"]))
            if research.get("audience_pain_points"):
                parts.append("Audience pain points: " + ", ".join(research["audience_pain_points"]))
            if research.get("recommended_angles"):
                parts.append("Suggested angles: " + ", ".join(research["recommended_angles"]))
            if research.get("viral_formats"):
                parts.append("Viral formats: " + ", ".join(research["viral_formats"]))
            if research.get("content_gaps"):
                parts.append("Content gaps: " + ", ".join(research["content_gaps"]))
            parts.append("--- END RESEARCH ---\n")

        parts.append(
            "Provide:\n"
            "- A primary content angle/thesis (primary_angle)\n"
            "- 5 hook options — specific, curiosity-driven (hooks)\n"
            "- 3-4 content pillars for the niche (content_pillars)\n"
            "- A 7-day content calendar — each day: day (1-7), topic, format, platform, hook (calendar)\n"
            "- The emotion to evoke (target_emotion)\n"
            "- 3 CTA options (cta_options)\n"
            "- Best formats for this niche+platform combo (recommended_formats)"
        )

        prompt = "\n".join(parts)

        try:
            result, tokens, provider = await self._llm_call_with_retry(
                prompt=prompt,
                response_model=StrategyOutput,
            )
            return AgentOutput(
                agent=self.name,
                status="done",
                data=result.model_dump(),
                tokens_used=tokens,
                provider=provider,
            )
        except Exception as exc:
            logger.error("StrategyAgent failed: %s", exc)
            return AgentOutput(
                agent=self.name,
                status="error",
                data={"error": str(exc)},
            )
