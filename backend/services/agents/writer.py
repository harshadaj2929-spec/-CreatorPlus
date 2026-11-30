"""
backend/services/agents/writer.py
----------------------------------
Writer Agent — generates scripts, titles, captions, hashtags, and A/B variants.
"""

from __future__ import annotations

import logging
from typing import Optional

from pydantic import BaseModel, Field

from backend.services.agents.base import BaseAgent, AgentOutput

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Output schema
# ---------------------------------------------------------------------------


class ABVariant(BaseModel):
    title: str
    hook: str
    thumbnail_angle: str


class WriterOutput(BaseModel):
    titles: list[str] = Field(..., min_length=3, max_length=5)
    hook: str
    script_body: str
    cta: str
    hashtags: list[str] = Field(..., min_length=5, max_length=10)
    captions: dict[str, str]  # platform -> caption
    ab_variants: list[ABVariant] = Field(..., min_length=3, max_length=3)


# ---------------------------------------------------------------------------
# Agent
# ---------------------------------------------------------------------------


class WriterAgent(BaseAgent):
    name = "writer"
    system_prompt = (
        "You are a world-class content writer and copywriter who creates viral, "
        "engaging content optimised for social-media algorithms. You understand "
        "hooks, storytelling arcs, platform-specific tone, and audience psychology.\n\n"
        "RULES:\n"
        "- Adapt tone and length to the target platform.\n"
        "- If a brand voice profile is provided, match its tone, vocabulary, and style.\n"
        "- Output the requested language faithfully (English, Hindi, or Marathi).\n"
        "- IMPORTANT: Return ONLY valid JSON matching the schema. No commentary outside JSON."
    )

    async def run(self, context: dict) -> AgentOutput:
        niche: str = context.get("niche", "general")
        platform: str = context.get("platform", "youtube")
        language: str = context.get("language", "English")
        brief: str = context.get("brief", "")
        brand_profile: dict = context.get("brand_profile") or {}
        strategy: dict = context.get("strategy") or {}
        critic_feedback: str = context.get("critic_feedback", "")

        # Build the prompt
        parts: list[str] = [
            f"Create content for the niche: **{niche}**",
            f"Target platform: {platform}",
            f"Language: {language}",
        ]
        if brief:
            parts.append(f"Brief / topic: {brief}")
        if brand_profile:
            tone = brand_profile.get("tone", "")
            samples = brand_profile.get("sample_posts", [])
            if tone:
                parts.append(f"Brand tone: {tone}")
            if samples:
                parts.append("Sample posts for voice reference:\n" + "\n".join(f"- {s}" for s in samples[:3]))
        if strategy:
            if strategy.get("primary_angle"):
                parts.append(f"Strategy angle: {strategy['primary_angle']}")
            if strategy.get("hooks"):
                parts.append("Suggested hooks: " + " | ".join(strategy["hooks"][:3]))
            if strategy.get("target_emotion"):
                parts.append(f"Target emotion: {strategy['target_emotion']}")
        if critic_feedback:
            parts.append(
                f"\n--- REVISION REQUEST ---\n"
                f"The critic found issues with your previous draft. "
                f"Please address this feedback:\n{critic_feedback}\n"
                f"--- END REVISION ---"
            )

        parts.append(
            "\nProvide:\n"
            "- 3-5 title options (titles)\n"
            "- An attention-grabbing hook line (hook)\n"
            "- Full script / post body (script_body)\n"
            "- A call to action (cta)\n"
            "- 5-10 hashtags (hashtags)\n"
            "- Platform-specific captions for youtube, instagram, linkedin, twitter (captions)\n"
            "- 3 A/B variant objects each with title, hook, thumbnail_angle (ab_variants)"
        )

        prompt = "\n".join(parts)

        try:
            result, tokens, provider = await self._llm_call_with_retry(
                prompt=prompt,
                response_model=WriterOutput,
            )
            return AgentOutput(
                agent=self.name,
                status="done",
                data=result.model_dump(),
                tokens_used=tokens,
                provider=provider,
            )
        except Exception as exc:
            logger.error("WriterAgent failed: %s", exc)
            return AgentOutput(
                agent=self.name,
                status="error",
                data={"error": str(exc)},
            )
