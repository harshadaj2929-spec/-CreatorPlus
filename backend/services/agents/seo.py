"""
backend/services/agents/seo.py
-------------------------------
SEO Agent — optimises the generated content for search and discovery:
keywords, titles, meta description, tags, hashtags, and alt text.
"""

from __future__ import annotations

import logging

from pydantic import BaseModel, Field

from backend.services.agents.base import BaseAgent, AgentOutput

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Output schema
# ---------------------------------------------------------------------------


class PlatformSEO(BaseModel):
    title: str
    description: str
    hashtags: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)


class SEOOutput(BaseModel):
    primary_keywords: list[str] = Field(..., min_length=3, max_length=8)
    secondary_keywords: list[str] = Field(default_factory=list)
    search_titles: list[str] = Field(..., min_length=3, max_length=5)
    meta_description: str
    tags: list[str] = Field(default_factory=list)
    hashtags: dict[str, list[str]] = Field(default_factory=dict)
    alt_text: list[str] = Field(default_factory=list)
    chapter_suggestions: list[str] = Field(default_factory=list)
    platform_seo: dict[str, PlatformSEO] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Agent
# ---------------------------------------------------------------------------


class SEOAgent(BaseAgent):
    name = "seo"
    system_prompt = (
        "You are an SEO specialist for creator content across YouTube, "
        "Instagram, LinkedIn, and X. You optimise titles, descriptions, tags, "
        "and hashtags for both search engines and platform recommendation "
        "algorithms.\n\n"
        "RULES:\n"
        "- Prioritise high-intent, searchable phrases over generic buzzwords.\n"
        "- YouTube titles ≤ 70 chars; meta description ≤ 160 chars.\n"
        "- Hashtags: YouTube 3-5, Instagram 8-12, LinkedIn 3-5, X 1-2.\n"
        "- IMPORTANT: Return ONLY valid JSON matching the schema. No commentary."
    )

    async def run(self, context: dict) -> AgentOutput:
        niche: str = context.get("niche", "general")
        platform: str = context.get("platform", "youtube")
        language: str = context.get("language", "English")
        writer_output: dict = context.get("writer_output") or {}
        research: dict = context.get("research") or {}

        parts: list[str] = [
            f"Optimise this creator content for SEO and discoverability.",
            f"Niche: {niche}",
            f"Primary platform: {platform}",
            f"Language: {language}",
        ]

        if writer_output.get("titles"):
            parts.append("Draft titles: " + " | ".join(writer_output["titles"][:3]))
        if writer_output.get("hook"):
            parts.append(f"Hook: {writer_output['hook']}")
        if writer_output.get("script_body"):
            parts.append(f"Body excerpt:\n{writer_output['script_body'][:600]}")
        if writer_output.get("hashtags"):
            parts.append("Existing hashtags: " + ", ".join(writer_output["hashtags"]))
        if research.get("trending_topics"):
            parts.append("Trending topics: " + ", ".join(research["trending_topics"][:5]))
        if research.get("recommended_angles"):
            parts.append("Recommended angles: " + ", ".join(research["recommended_angles"][:3]))

        parts.append(
            "\nProduce:\n"
            "- primary_keywords: 3-8 high-value search keywords\n"
            "- secondary_keywords: supporting long-tail keywords\n"
            "- search_titles: 3-5 SEO-optimised title variants (≤70 chars)\n"
            "- meta_description: compelling ≤160 char description\n"
            "- tags: platform search tags (lowercase, no #)\n"
            "- hashtags: object with keys youtube, instagram, linkedin, twitter — each a list of hashtags including '#'\n"
            "- alt_text: 2-4 accessibility descriptions for the visuals\n"
            "- chapter_suggestions: 4-8 timestamped chapter titles\n"
            "- platform_seo: object with keys youtube, instagram, linkedin, twitter — each {title, description, hashtags, keywords}"
        )

        prompt = "\n".join(parts)

        try:
            result, tokens, provider = await self._llm_call_with_retry(
                prompt=prompt,
                response_model=SEOOutput,
            )
            return AgentOutput(
                agent=self.name,
                status="done",
                data=result.model_dump(),
                tokens_used=tokens,
                provider=provider,
            )
        except Exception as exc:
            logger.error("SEOAgent failed: %s", exc)
            return AgentOutput(
                agent=self.name,
                status="error",
                data={"error": str(exc)},
            )
