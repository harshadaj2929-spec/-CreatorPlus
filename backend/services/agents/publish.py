"""
backend/services/agents/publish.py
-----------------------------------
Publishing Prep Agent — turns finished content into a ready-to-post package:
checklist, schedule, captions, asset list, and metadata.
"""

from __future__ import annotations

import logging

from pydantic import BaseModel, Field

from backend.services.agents.base import BaseAgent, AgentOutput

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Output schema
# ---------------------------------------------------------------------------


class ScheduledPost(BaseModel):
    platform: str
    day_offset: int = Field(..., ge=0, le=30)
    best_time_local: str
    caption_ready: bool = True
    notes: str = ""


class PublishOutput(BaseModel):
    checklist: list[str] = Field(..., min_length=3, max_length=10)
    schedule: list[ScheduledPost] = Field(default_factory=list)
    asset_checklist: list[str] = Field(default_factory=list)
    file_naming: dict[str, str] = Field(default_factory=dict)
    disclosure_notes: list[str] = Field(default_factory=list)
    repurpose_map: dict[str, str] = Field(default_factory=dict)
    final_score_readiness: int = Field(default=0, ge=0, le=100)


# ---------------------------------------------------------------------------
# Agent
# ---------------------------------------------------------------------------


class PublishAgent(BaseAgent):
    name = "publish"
    system_prompt = (
        "You are a publishing operations manager for creator content. You turn "
        "finished drafts into a ready-to-post package: a pre-flight checklist, "
        "an optimal posting schedule, asset requirements, file naming "
        "conventions, and platform disclosure notes.\n\n"
        "RULES:\n"
        "- Be concrete and actionable — every checklist item must be checkable.\n"
        "- Suggest realistic best posting times per platform.\n"
        "- IMPORTANT: Return ONLY valid JSON matching the schema. No commentary."
    )

    async def run(self, context: dict) -> AgentOutput:
        niche: str = context.get("niche", "general")
        platform: str = context.get("platform", "youtube")
        writer_output: dict = context.get("writer_output") or {}
        repurpose: dict = context.get("repurpose_output") or {}
        visual: dict = context.get("visual_output") or {}
        seo: dict = context.get("seo_output") or {}

        parts: list[str] = [
            f"Prepare this content pack for publishing.",
            f"Niche: {niche}",
            f"Primary platform: {platform}",
        ]

        title = ""
        if writer_output.get("titles"):
            title = writer_output["titles"][0]
            parts.append(f"Chosen title: {title}")
        elif writer_output.get("hook"):
            parts.append(f"Hook: {writer_output['hook'][:200]}")

        if repurpose:
            available = [k for k, v in repurpose.items() if v and isinstance(v, dict)]
            parts.append("Repurposed formats available: " + ", ".join(available))
        if visual.get("thumbnail", {}).get("url"):
            parts.append("Thumbnail asset: generated")
        if visual.get("post_image", {}).get("url"):
            parts.append("Post image asset: generated")
        if seo.get("meta_description"):
            parts.append(f"SEO meta description: {seo['meta_description']}")

        parts.append(
            "\nProduce:\n"
            "- checklist: 4-8 pre-publish verification steps\n"
            "- schedule: one entry per available platform with day_offset (0=launch day), best_time_local (e.g. 'Tue 18:00'), notes\n"
            "- asset_checklist: images/thumbnails/captions needed per platform\n"
            "- file_naming: suggested filenames per asset type (thumbnail, post_image, carousel)\n"
            "- disclosure_notes: FTC/platform disclosure reminders if applicable\n"
            "- repurpose_map: map of platform -> which repurpose output key to use\n"
            "- final_score_readiness: integer 0-100 estimating publish-readiness"
        )

        prompt = "\n".join(parts)

        try:
            result, tokens, provider = await self._llm_call_with_retry(
                prompt=prompt,
                response_model=PublishOutput,
            )
            return AgentOutput(
                agent=self.name,
                status="done",
                data=result.model_dump(),
                tokens_used=tokens,
                provider=provider,
            )
        except Exception as exc:
            logger.error("PublishAgent failed: %s", exc)
            return AgentOutput(
                agent=self.name,
                status="error",
                data={"error": str(exc)},
            )
