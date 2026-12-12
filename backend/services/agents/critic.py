"""
backend/services/agents/critic.py
-----------------------------------
Critic Agent — scores content and triggers revision loops.
"""

from __future__ import annotations

import logging

from pydantic import BaseModel, Field

from backend.services.agents.base import BaseAgent, AgentOutput

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Output schema
# ---------------------------------------------------------------------------


class CriticOutput(BaseModel):
    overall_score: int = Field(..., ge=0, le=100)
    hook_score: int = Field(..., ge=0, le=100)
    clarity_score: int = Field(..., ge=0, le=100)
    brand_fit_score: int = Field(..., ge=0, le=100)
    platform_fit_score: int = Field(..., ge=0, le=100)
    passed: bool
    feedback: str
    suggestions: list[str]
    revised_titles: list[str] = Field(default_factory=list)
    revised_hook: str = ""


# ---------------------------------------------------------------------------
# Agent
# ---------------------------------------------------------------------------


class CriticAgent(BaseAgent):
    name = "critic"
    system_prompt = (
        "You are a harsh but fair content critic and quality-assurance reviewer. "
        "You evaluate content objectively across multiple dimensions and provide "
        "actionable, specific feedback.\n\n"
        "Scoring guide (0-100):\n"
        "- 90-100: Exceptional — publish immediately\n"
        "- 75-89:  Strong — minor tweaks only\n"
        "- 60-74:  Decent — needs noticeable improvement\n"
        "- 40-59:  Weak — significant rewrite needed\n"
        "- 0-39:   Poor — start over\n\n"
        "Set 'passed' to true ONLY when overall_score >= the threshold.\n"
        "If the score is below threshold, provide revised_titles and revised_hook.\n\n"
        "IMPORTANT: Return ONLY valid JSON matching the schema. No commentary outside JSON."
    )

    async def run(self, context: dict) -> AgentOutput:
        writer_output: dict = context.get("writer_output") or {}
        platform: str = context.get("platform", "youtube")
        niche: str = context.get("niche", "general")
        brand_profile: dict = context.get("brand_profile") or {}
        threshold: int = context.get("threshold", 65)

        parts: list[str] = [
            f"Review the following content for the **{niche}** niche on **{platform}**.",
            f"Pass threshold: {threshold}/100\n",
        ]

        if brand_profile.get("tone"):
            parts.append(f"Brand tone to match: {brand_profile['tone']}")

        parts.append("--- CONTENT TO REVIEW ---")
        if writer_output.get("titles"):
            parts.append("Titles: " + " | ".join(writer_output["titles"]))
        if writer_output.get("hook"):
            parts.append(f"Hook: {writer_output['hook']}")
        if writer_output.get("script_body"):
            body = writer_output["script_body"]
            parts.append(f"Body (first 1500 chars): {body[:1500]}")
        if writer_output.get("cta"):
            parts.append(f"CTA: {writer_output['cta']}")
        if writer_output.get("hashtags"):
            parts.append("Hashtags: " + ", ".join(writer_output["hashtags"]))
        parts.append("--- END CONTENT ---\n")

        parts.append(
            "Score this content on:\n"
            "1. hook_score — Is the hook attention-grabbing in the first 3 seconds?\n"
            "2. clarity_score — Is the message clear, well-structured, and easy to follow?\n"
            "3. brand_fit_score — Does it match the brand tone and voice?\n"
            "4. platform_fit_score — Is it optimised for the target platform's format?\n"
            "5. overall_score — Weighted average of all dimensions.\n\n"
            "If overall_score < threshold, provide:\n"
            "- Specific suggestions for improvement\n"
            "- Revised title options\n"
            "- A revised hook"
        )

        prompt = "\n".join(parts)

        try:
            result, tokens, provider = await self._llm_call_with_retry(
                prompt=prompt,
                response_model=CriticOutput,
            )
            return AgentOutput(
                agent=self.name,
                status="done",
                data=result.model_dump(),
                tokens_used=tokens,
                provider=provider,
            )
        except Exception as exc:
            logger.error("CriticAgent failed: %s", exc)
            return AgentOutput(
                agent=self.name,
                status="error",
                data={"error": str(exc)},
            )

    async def run_with_revision(
        self,
        context: dict,
        writer_agent: BaseAgent,
        max_revisions: int = 2,
    ) -> tuple[AgentOutput, AgentOutput, int]:
        """Run critic, then loop writer-revision if score is below threshold.

        Returns (critic_output, final_writer_output, revision_count).
        """
        threshold = context.get("threshold", 65)
        writer_output = context.get("writer_output", {})
        revision_count = 0
        last_score: int | None = None
        critic_result: AgentOutput | None = None

        for _ in range(max_revisions + 1):
            # Score current content
            critic_ctx = {**context, "writer_output": writer_output}
            critic_result = await self.run(critic_ctx)

            if critic_result.status == "error":
                return critic_result, AgentOutput(
                    agent="writer", status="done", data=writer_output
                ), revision_count

            score = critic_result.data.get("overall_score", 100)
            passed = critic_result.data.get("passed", True)

            if passed or score >= threshold:
                return critic_result, AgentOutput(
                    agent="writer", status="done", data=writer_output
                ), revision_count

            # Stop early when a revision did not improve the score — another
            # writer pass is unlikely to help and doubles pipeline latency.
            if last_score is not None and score <= last_score:
                logger.info(
                    "Critic score %d did not improve over %d — accepting current draft.",
                    score, last_score,
                )
                break

            if revision_count >= max_revisions:
                break

            # Need revision — feed critic feedback to writer
            last_score = score
            revision_count += 1
            logger.info(
                "Critic score %d < %d — requesting revision %d",
                score, threshold, revision_count,
            )

            feedback = critic_result.data.get("feedback", "")
            suggestions = critic_result.data.get("suggestions", [])
            revision_ctx = {
                **context,
                "critic_feedback": (
                    f"Score: {score}/100. {feedback}\n"
                    f"Suggestions: {'; '.join(suggestions)}"
                ),
            }
            writer_result = await writer_agent.run(revision_ctx)
            if writer_result.status == "done":
                writer_output = writer_result.data

        return critic_result, AgentOutput(
            agent="writer", status="done", data=writer_output
        ), revision_count
