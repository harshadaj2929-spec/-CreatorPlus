"""
backend/services/agents/base.py
--------------------------------
Base classes shared by every CreatorPulse AI agent.

All concrete agents should subclass :class:`BaseAgent` and implement
:meth:`BaseAgent.run`.  The helper :meth:`BaseAgent._llm_call_with_retry`
handles LLM invocation, optional JSON parsing into a Pydantic model, and a
single retry cycle when the model returns malformed JSON.

Typical usage::

    from backend.services.agents.base import BaseAgent, AgentOutput
    from pydantic import BaseModel

    class MyOutput(BaseModel):
        summary: str
        score: int

    class MyAgent(BaseAgent):
        name = "my_agent"
        system_prompt = "You are a helpful assistant."

        async def run(self, context: dict) -> AgentOutput:
            result, tokens, provider = await self._llm_call_with_retry(
                prompt=context["user_query"],
                system=self.system_prompt,
                response_model=MyOutput,
            )
            return AgentOutput(
                agent=self.name,
                status="done",
                data=result.model_dump(),
                tokens_used=tokens,
                provider=provider,
            )
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from pydantic import BaseModel

from backend.services import llm as llm_service

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Shared output schema
# ---------------------------------------------------------------------------


class AgentOutput(BaseModel):
    """Standardised envelope returned by every agent's :meth:`BaseAgent.run`.

    Attributes
    ----------
    agent:
        Name of the agent that produced this output (matches
        :attr:`BaseAgent.name`).
    status:
        ``"done"`` on success, ``"error"`` when the agent could not complete
        its task.
    data:
        Arbitrary JSON-serialisable payload produced by the agent.
    tokens_used:
        Approximate number of tokens consumed (``len(response_text) // 4``).
    provider:
        LLM provider that was used (``"groq"``, ``"gemini"``, or ``"mock"``).
    """

    agent: str
    status: str  # "done" | "error"
    data: dict
    tokens_used: int = 0
    provider: str = "mock"


# ---------------------------------------------------------------------------
# Base agent
# ---------------------------------------------------------------------------


class BaseAgent:
    """Abstract base class for all CreatorPulse AI agents.

    Subclass this and override :attr:`name`, :attr:`system_prompt`, and
    :meth:`run`.

    Attributes
    ----------
    name:
        Human-readable identifier for the agent (used in logs and
        :class:`AgentOutput`).
    system_prompt:
        Default system message sent to the LLM for every call made through
        :meth:`_llm_call_with_retry`.
    """

    name: str = "base"
    system_prompt: str = ""

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    async def run(self, context: dict) -> AgentOutput:
        """Execute the agent's primary task.

        Parameters
        ----------
        context:
            A dictionary of inputs assembled by the orchestrator.  The exact
            keys depend on the concrete agent.

        Returns
        -------
        AgentOutput
            Structured result containing the agent's output, token usage, and
            the LLM provider that was used.

        Raises
        ------
        NotImplementedError
            Always – subclasses must override this method.
        """
        raise NotImplementedError(
            f"Agent '{self.name}' must implement the run() method."
        )

    # ------------------------------------------------------------------
    # LLM helper
    # ------------------------------------------------------------------

    async def _llm_call_with_retry(
        self,
        prompt: str,
        system: str = "",
        response_model: type[BaseModel] | None = None,
        max_retries: int = 1,
    ) -> tuple[str | BaseModel, int, str]:
        """Invoke the LLM and optionally parse the response into a Pydantic model.

        Workflow
        ~~~~~~~~
        1. Call :func:`backend.services.llm.complete` with *prompt* and
           *system*.
        2. If *response_model* is ``None``, return the raw text string.
        3. Otherwise attempt ``json.loads`` on the response text and validate
           it with *response_model*.
        4. On ``json.JSONDecodeError`` or Pydantic ``ValidationError``:

           a. Append a schema-correction instruction to *prompt*.
           b. Call the LLM once more.
           c. If the second attempt also fails, raise :class:`ValueError`.

        Parameters
        ----------
        prompt:
            The user-facing prompt sent to the LLM.
        system:
            Optional system-level instruction.  Falls back to
            :attr:`system_prompt` when empty.
        response_model:
            Optional Pydantic model class.  When provided the LLM response is
            expected to be valid JSON conforming to the model's schema.
        max_retries:
            Number of JSON-fix retries allowed (default: ``1``).

        Returns
        -------
        tuple[str | BaseModel, int, str]
            A 3-tuple of:

            * **result** – the raw response string *or* a validated
              *response_model* instance.
            * **tokens_approx** – ``len(response_text) // 4``.
            * **provider** – the LLM provider name (``"groq"``, ``"gemini"``,
              or ``"mock"``).

        Raises
        ------
        ValueError
            When *response_model* is set and the LLM returns invalid JSON
            after all retries are exhausted.
        """
        effective_system = system or self.system_prompt

        # First LLM call.
        response_text: str = await llm_service.complete(
            prompt=prompt,
            system=effective_system,
        )
        tokens_approx: int = len(response_text) // 4
        provider = (
            llm_service.get_last_provider()
            if hasattr(llm_service, "get_last_provider")
            else llm_service.get_active_provider()
        )

        # No structured output required – return raw text.
        if response_model is None:
            return response_text, tokens_approx, provider

        # Attempt structured JSON parsing.
        for attempt in range(max_retries + 1):
            try:
                # Strip markdown code fences if the model wrapped the JSON.
                cleaned = _strip_code_fences(response_text)
                parsed: dict[str, Any] = json.loads(cleaned)
                instance = response_model.model_validate(parsed)
                return instance, tokens_approx, provider

            except (json.JSONDecodeError, ValueError, Exception) as exc:  # noqa: BLE001
                if attempt >= max_retries:
                    raise ValueError(
                        f"Agent '{self.name}': LLM returned invalid JSON after "
                        f"{max_retries + 1} attempt(s). "
                        f"Last error: {exc}. "
                        f"Raw response (first 500 chars): {response_text[:500]!r}"
                    ) from exc

                # Build a corrective prompt and retry.
                schema_str = json.dumps(
                    response_model.model_json_schema(), indent=2
                )
                corrective_suffix = (
                    f"\n\nReturn ONLY valid JSON matching this schema:\n{schema_str}"
                )
                corrected_prompt = prompt + corrective_suffix

                logger.warning(
                    "Agent '%s': JSON parse failed (%s). "
                    "Retrying with schema correction (attempt %d/%d).",
                    self.name,
                    exc,
                    attempt + 2,
                    max_retries + 1,
                )

                response_text = await llm_service.complete(
                    prompt=corrected_prompt,
                    system=effective_system,
                )
                tokens_approx += len(response_text) // 4
                provider = (
                    llm_service.get_last_provider()
                    if hasattr(llm_service, "get_last_provider")
                    else llm_service.get_active_provider()
                )

        # Unreachable – loop always raises or returns inside the body.
        raise RuntimeError("_llm_call_with_retry: unexpected exit from retry loop.")


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------


def _strip_code_fences(text: str) -> str:
    """Remove Markdown code fences (``` … ```) wrapping a JSON blob.

    Some LLMs wrap JSON output in triple-backtick code blocks.  This helper
    strips the fences so that :func:`json.loads` can parse the content.

    Parameters
    ----------
    text:
        Raw LLM response text.

    Returns
    -------
    str
        The text with leading/trailing code fences removed, or the original
        text unchanged when no fences are detected.
    """
    stripped = text.strip()
    if stripped.startswith("```"):
        # Remove the opening fence line (e.g. "```json").
        first_newline = stripped.find("\n")
        if first_newline != -1:
            stripped = stripped[first_newline + 1 :]
        # Remove the closing fence.
        if stripped.endswith("```"):
            stripped = stripped[: stripped.rfind("```")]
    return stripped.strip()
