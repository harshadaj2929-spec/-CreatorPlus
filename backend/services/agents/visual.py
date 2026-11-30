"""
backend/services/agents/visual.py
-----------------------------------
Visual Agent — generates image prompts via LLM, then calls Pollinations/HF
to create actual images.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import random

from pydantic import BaseModel, Field

from backend.services.agents.base import BaseAgent, AgentOutput
from backend.services import cache, image_gen

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Output schemas
# ---------------------------------------------------------------------------


class ImagePromptsOutput(BaseModel):
    """Intermediate schema: LLM generates image description prompts."""
    thumbnail_prompt: str
    post_image_prompt: str
    carousel_prompts: list[str] = Field(..., min_length=3, max_length=5)
    style_notes: str


class ImageSlide(BaseModel):
    prompt: str
    url: str
    caption: str = ""


class VisualOutput(BaseModel):
    thumbnail: dict  # {"prompt": str, "url": str, "style": str}
    post_image: dict
    carousel_slides: list[ImageSlide]
    style_preset: str
    brand_colors_used: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Agent
# ---------------------------------------------------------------------------


class VisualAgent(BaseAgent):
    name = "visual"
    system_prompt = (
        "You are a creative director who writes vivid, specific image prompts "
        "for AI image generators. Your prompts should describe composition, "
        "lighting, colour palette, mood, and style clearly.\n\n"
        "RULES:\n"
        "- Match the style preset (minimal, bold, cinematic, cartoon).\n"
        "- Include brand colours if provided.\n"
        "- Thumbnail prompts should be eye-catching with clear focal points.\n"
        "- Carousel slide prompts should tell a visual story.\n"
        "- IMPORTANT: Return ONLY valid JSON matching the schema. No commentary."
    )

    # ------------------------------------------------------------------
    # Image generation helpers
    # ------------------------------------------------------------------

    async def _generate_image(
        self, prompt: str, width: int = 1280, height: int = 720
    ) -> str:
        """Generate a verified image via image_gen (Pollinations → HF fallback).

        Returns the local media URL on success, "" on failure — error payloads
        are never surfaced as images.
        """
        key = f"img:{hashlib.md5(f'{prompt}:{width}x{height}'.encode()).hexdigest()}"
        cached = cache.get(key)
        if cached:
            return cached

        result = await image_gen.generate_image(
            prompt=prompt,
            width=width,
            height=height,
            seed=random.randint(1, 999_999),
            max_retries=2,
        )
        url = result.get("url") or ""
        if url:
            cache.set(key, url, ttl=86400)
        return url

    # ------------------------------------------------------------------
    # Main run
    # ------------------------------------------------------------------

    async def run(self, context: dict) -> AgentOutput:
        niche: str = context.get("niche", "general")
        platform: str = context.get("platform", "youtube")
        writer_output: dict = context.get("writer_output") or {}
        style_preset: str = context.get("style_preset", "bold")
        brand_colors: list[str] = context.get("brand_colors") or []

        # Step 1: Generate image prompts via LLM
        parts: list[str] = [
            f"Create image prompts for content in the **{niche}** niche.",
            f"Platform: {platform}",
            f"Style preset: {style_preset}",
        ]
        if brand_colors:
            parts.append(f"Brand colours: {', '.join(brand_colors)}")
        if writer_output.get("titles"):
            parts.append(f"Content title: {writer_output['titles'][0]}")
        if writer_output.get("hook"):
            parts.append(f"Hook: {writer_output['hook']}")
        if writer_output.get("script_body"):
            parts.append(f"Content summary: {writer_output['script_body'][:300]}")

        parts.append(
            "\nGenerate:\n"
            "- thumbnail_prompt: vivid description for a YouTube-style thumbnail\n"
            "- post_image_prompt: description for a social media post image\n"
            "- carousel_prompts: 3-5 image descriptions for carousel slides\n"
            "- style_notes: notes about the visual style applied"
        )

        prompt = "\n".join(parts)

        try:
            prompts_result, tokens, provider = await self._llm_call_with_retry(
                prompt=prompt,
                response_model=ImagePromptsOutput,
            )

            # Step 2: Generate actual images concurrently
            image_tasks = [
                self._generate_image(prompts_result.thumbnail_prompt),
                self._generate_image(prompts_result.post_image_prompt),
            ]
            for cp in prompts_result.carousel_prompts:
                image_tasks.append(self._generate_image(cp, 1080, 1080))

            image_urls = await asyncio.gather(*image_tasks, return_exceptions=True)

            # Step 3: Assemble output
            thumbnail_url = image_urls[0] if not isinstance(image_urls[0], Exception) else ""
            post_url = image_urls[1] if not isinstance(image_urls[1], Exception) else ""

            carousel_slides = []
            for i, cp in enumerate(prompts_result.carousel_prompts):
                idx = i + 2
                url = image_urls[idx] if idx < len(image_urls) and not isinstance(image_urls[idx], Exception) else ""
                carousel_slides.append(
                    ImageSlide(prompt=cp, url=url, caption=f"Slide {i + 1}").model_dump()
                )

            output = VisualOutput(
                thumbnail={
                    "prompt": prompts_result.thumbnail_prompt,
                    "url": thumbnail_url,
                    "style": style_preset,
                },
                post_image={
                    "prompt": prompts_result.post_image_prompt,
                    "url": post_url,
                    "style": style_preset,
                },
                carousel_slides=[ImageSlide(**s) for s in carousel_slides],
                style_preset=style_preset,
                brand_colors_used=brand_colors,
            )

            return AgentOutput(
                agent=self.name,
                status="done",
                data=output.model_dump(),
                tokens_used=tokens,
                provider=provider,
            )
        except Exception as exc:
            logger.error("VisualAgent failed: %s", exc)
            return AgentOutput(
                agent=self.name,
                status="error",
                data={"error": str(exc)},
            )
