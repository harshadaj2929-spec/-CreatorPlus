"""
backend/services/agents/orchestrator.py
-----------------------------------------
Pipeline orchestrator — chains Research → Strategy → Writer → Critic →
Visual → Repurpose and streams SSE events.
"""

from __future__ import annotations

import json
import logging
import time
from typing import AsyncGenerator

from backend.services.agents.base import AgentOutput
from backend.services.agents.research import ResearchAgent
from backend.services.agents.strategy import StrategyAgent
from backend.services.agents.writer import WriterAgent
from backend.services.agents.critic import CriticAgent
from backend.services.agents.visual import VisualAgent
from backend.services.agents.repurpose import RepurposeAgent
from backend.services.agents.seo import SEOAgent
from backend.services.agents.publish import PublishAgent
from backend.services import db
from backend.services.llm import get_active_provider

logger = logging.getLogger(__name__)

MAX_LLM_CALLS_PER_RUN = 25


def _sse(event: str, **kwargs) -> str:
    """Format an SSE data line."""
    payload = {"event": event, "timestamp": time.time(), **kwargs}
    return json.dumps(payload)


async def run_pipeline(context: dict) -> AsyncGenerator[str, None]:
    """Execute the full agent pipeline, yielding SSE event strings.

    Parameters
    ----------
    context : dict
        Must contain at least ``niche``.  Optional keys: ``platform``,
        ``language``, ``brief``, ``style_preset``, ``threshold``,
        ``user_id``, ``project_id``, ``brand_profile``, ``brand_colors``.
    """
    user_id = context.get("user_id", "anonymous")
    niche = context.get("niche", "general")
    platform = context.get("platform", "youtube")
    language = context.get("language", "English")
    threshold = context.get("threshold", 65)
    style_preset = context.get("style_preset", "bold")

    total_tokens = 0
    total_llm_calls = 0
    pipeline_results: dict = {}

    # Instantiate agents
    research_agent = ResearchAgent()
    strategy_agent = StrategyAgent()
    writer_agent = WriterAgent()
    critic_agent = CriticAgent()
    visual_agent = VisualAgent()
    repurpose_agent = RepurposeAgent()
    seo_agent = SEOAgent()
    publish_agent = PublishAgent()

    agent_pipeline = [
        ("research", research_agent),
        ("strategy", strategy_agent),
        ("writer", writer_agent),
        ("critic", critic_agent),
        ("visual", visual_agent),
        ("repurpose", repurpose_agent),
    ]

    # Build the brand profile from DB if available
    brand_profile = context.get("brand_profile") or {}
    if not brand_profile and user_id != "anonymous":
        bp = db.get_brand_profile(user_id)
        if bp:
            brand_profile = bp

    # Create a project record if not provided
    project_id = context.get("project_id")
    if not project_id:
        proj = db.create_project(user_id, {
            "title": f"{niche} — {platform}",
            "niche": niche,
            "platform": platform,
            "status": "running",
        })
        project_id = proj.get("id")

    # --- RESEARCH ---
    yield _sse("agent_start", agent="research")
    try:
        total_llm_calls += 1
        research_result = await research_agent.run({
            "niche": niche,
            "platform": platform,
        })
        pipeline_results["research"] = research_result.data
        total_tokens += research_result.tokens_used
        yield _sse(
            "agent_done", agent="research",
            data=research_result.data,
            tokens=research_result.tokens_used,
            provider=research_result.provider,
        )
    except Exception as exc:
        logger.error("Research agent error: %s", exc)
        pipeline_results["research"] = {}
        yield _sse("agent_error", agent="research", error=str(exc))

    # --- STRATEGY ---
    if total_llm_calls < MAX_LLM_CALLS_PER_RUN:
        yield _sse("agent_start", agent="strategy")
        try:
            total_llm_calls += 1
            strategy_result = await strategy_agent.run({
                "niche": niche,
                "platform": platform,
                "language": language,
                "research": pipeline_results.get("research", {}),
                "brand_profile": brand_profile,
            })
            pipeline_results["strategy"] = strategy_result.data
            total_tokens += strategy_result.tokens_used
            yield _sse(
                "agent_done", agent="strategy",
                data=strategy_result.data,
                tokens=strategy_result.tokens_used,
                provider=strategy_result.provider,
            )
        except Exception as exc:
            logger.error("Strategy agent error: %s", exc)
            pipeline_results["strategy"] = {}
            yield _sse("agent_error", agent="strategy", error=str(exc))

    # --- WRITER ---
    if total_llm_calls < MAX_LLM_CALLS_PER_RUN:
        yield _sse("agent_start", agent="writer")
        try:
            total_llm_calls += 1
            writer_result = await writer_agent.run({
                "niche": niche,
                "platform": platform,
                "language": language,
                "brief": context.get("brief", ""),
                "brand_profile": brand_profile,
                "strategy": pipeline_results.get("strategy", {}),
            })
            pipeline_results["writer"] = writer_result.data
            total_tokens += writer_result.tokens_used
            yield _sse(
                "agent_done", agent="writer",
                data=writer_result.data,
                tokens=writer_result.tokens_used,
                provider=writer_result.provider,
            )
        except Exception as exc:
            logger.error("Writer agent error: %s", exc)
            pipeline_results["writer"] = {}
            yield _sse("agent_error", agent="writer", error=str(exc))

    # --- CRITIC (with revision loop) ---
    if total_llm_calls < MAX_LLM_CALLS_PER_RUN and pipeline_results.get("writer"):
        yield _sse("agent_start", agent="critic")
        try:
            revision_count = 0
            writer_data = pipeline_results["writer"]
            # Only spend a costly writer revision on clear failures. Scores that
            # are close to the threshold are accepted to keep the pipeline fast.
            revision_threshold = max(0, threshold - 5)

            for rev in range(2):  # initial review + at most 1 revision (latency cap)
                total_llm_calls += 1
                if total_llm_calls >= MAX_LLM_CALLS_PER_RUN:
                    break

                critic_result = await critic_agent.run({
                    "writer_output": writer_data,
                    "platform": platform,
                    "niche": niche,
                    "brand_profile": brand_profile,
                    "threshold": threshold,
                })

                if critic_result.status == "error":
                    break

                total_tokens += critic_result.tokens_used
                score = critic_result.data.get("overall_score", 100)
                passed = critic_result.data.get("passed", True)

                if passed or score >= revision_threshold or rev >= 1:
                    break

                # Revision needed
                revision_count += 1
                yield _sse("revision_start", agent="writer", revision=revision_count, score=score)

                total_llm_calls += 1
                feedback = critic_result.data.get("feedback", "")
                suggestions = critic_result.data.get("suggestions", [])

                writer_revision = await writer_agent.run({
                    "niche": niche,
                    "platform": platform,
                    "language": language,
                    "brief": context.get("brief", ""),
                    "brand_profile": brand_profile,
                    "strategy": pipeline_results.get("strategy", {}),
                    "critic_feedback": f"Score: {score}/100. {feedback} Suggestions: {'; '.join(suggestions)}",
                })

                if writer_revision.status == "done":
                    writer_data = writer_revision.data
                    pipeline_results["writer"] = writer_data
                    total_tokens += writer_revision.tokens_used
                    yield _sse("revision_done", agent="writer", revision=revision_count)

            pipeline_results["critic"] = critic_result.data
            pipeline_results["critic"]["revision_count"] = revision_count
            yield _sse(
                "agent_done", agent="critic",
                data=pipeline_results["critic"],
                tokens=critic_result.tokens_used,
                provider=critic_result.provider,
            )
        except Exception as exc:
            logger.error("Critic agent error: %s", exc)
            pipeline_results["critic"] = {}
            yield _sse("agent_error", agent="critic", error=str(exc))

    # --- SEO ---
    if total_llm_calls < MAX_LLM_CALLS_PER_RUN and pipeline_results.get("writer"):
        yield _sse("agent_start", agent="seo")
        try:
            total_llm_calls += 1
            seo_result = await seo_agent.run({
                "niche": niche,
                "platform": platform,
                "language": language,
                "writer_output": pipeline_results.get("writer", {}),
                "research": pipeline_results.get("research", {}),
            })
            pipeline_results["seo"] = seo_result.data
            total_tokens += seo_result.tokens_used
            yield _sse(
                "agent_done", agent="seo",
                data=seo_result.data,
                tokens=seo_result.tokens_used,
                provider=seo_result.provider,
            )
        except Exception as exc:
            logger.error("SEO agent error: %s", exc)
            pipeline_results["seo"] = {}
            yield _sse("agent_error", agent="seo", error=str(exc))

    # --- VISUAL ---
    if total_llm_calls < MAX_LLM_CALLS_PER_RUN:
        yield _sse("agent_start", agent="visual")
        try:
            total_llm_calls += 1
            visual_result = await visual_agent.run({
                "niche": niche,
                "platform": platform,
                "writer_output": pipeline_results.get("writer", {}),
                "style_preset": style_preset,
                "brand_colors": context.get("brand_colors", []),
            })
            pipeline_results["visual"] = visual_result.data
            total_tokens += visual_result.tokens_used
            yield _sse(
                "agent_done", agent="visual",
                data=visual_result.data,
                tokens=visual_result.tokens_used,
                provider=visual_result.provider,
            )
        except Exception as exc:
            logger.error("Visual agent error: %s", exc)
            pipeline_results["visual"] = {}
            yield _sse("agent_error", agent="visual", error=str(exc))

    # --- REPURPOSE ---
    if total_llm_calls < MAX_LLM_CALLS_PER_RUN and pipeline_results.get("writer"):
        yield _sse("agent_start", agent="repurpose")
        try:
            total_llm_calls += 1
            repurpose_result = await repurpose_agent.run({
                "writer_output": pipeline_results.get("writer", {}),
                "niche": niche,
                "language": language,
                "brand_profile": brand_profile,
            })
            pipeline_results["repurpose"] = repurpose_result.data
            total_tokens += repurpose_result.tokens_used
            yield _sse(
                "agent_done", agent="repurpose",
                data=repurpose_result.data,
                tokens=repurpose_result.tokens_used,
                provider=repurpose_result.provider,
            )
        except Exception as exc:
            logger.error("Repurpose agent error: %s", exc)
            pipeline_results["repurpose"] = {}
            yield _sse("agent_error", agent="repurpose", error=str(exc))

    # --- PUBLISH (publishing prep) ---
    if total_llm_calls < MAX_LLM_CALLS_PER_RUN:
        yield _sse("agent_start", agent="publish")
        try:
            total_llm_calls += 1
            publish_result = await publish_agent.run({
                "niche": niche,
                "platform": platform,
                "writer_output": pipeline_results.get("writer", {}),
                "repurpose_output": pipeline_results.get("repurpose", {}),
                "visual_output": pipeline_results.get("visual", {}),
                "seo_output": pipeline_results.get("seo", {}),
            })
            pipeline_results["publish"] = publish_result.data
            total_tokens += publish_result.tokens_used
            yield _sse(
                "agent_done", agent="publish",
                data=publish_result.data,
                tokens=publish_result.tokens_used,
                provider=publish_result.provider,
            )
        except Exception as exc:
            logger.error("Publish agent error: %s", exc)
            pipeline_results["publish"] = {}
            yield _sse("agent_error", agent="publish", error=str(exc))

    # --- Save results to DB ---
    try:
        if project_id:
            db.update_project(project_id, {"status": "done"})
            db.create_content_item({
                "project_id": project_id,
                "type": "pipeline_output",
                "body": pipeline_results,
            })
            # Log the agent run
            db.create_agent_run(
                project_id=project_id,
                user_id=user_id,
                llm_provider=get_active_provider(),
            )
    except Exception as exc:
        logger.error("Failed to save pipeline results: %s", exc)

    # --- Complete ---
    yield _sse(
        "run_complete",
        total_tokens=total_tokens,
        total_llm_calls=total_llm_calls,
        provider=get_active_provider(),
        project_id=project_id,
        results=pipeline_results,
    )
