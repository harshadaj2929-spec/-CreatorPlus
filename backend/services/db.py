"""
backend/services/db.py
-----------------------
Supabase client wrapper for CreatorPulse AI v2.

All public functions are designed to be **safe to call even when Supabase
credentials are absent**.  When ``SUPABASE_URL`` or
``SUPABASE_SERVICE_ROLE_KEY`` are not set, every function logs a warning once
and returns an empty / ``None`` value instead of raising an exception.

Configuration
~~~~~~~~~~~~~
Set the following environment variables before starting the application:

``SUPABASE_URL``
    The full URL of your Supabase project, e.g.
    ``https://xyzcompany.supabase.co``.

``SUPABASE_SERVICE_ROLE_KEY``
    The service-role (admin) JWT for your Supabase project.  **Never expose
    this key to the browser.**

Usage
~~~~~
::

    from backend.services import db

    profile = db.get_brand_profile(user_id="abc123")
    if profile:
        print(profile["brand_name"])
"""

from __future__ import annotations

import logging
import os
from typing import Any

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Lazy singleton
# ---------------------------------------------------------------------------

_client: Any = None          # supabase.Client | None
_warned_no_config: bool = False   # emit the "no config" warning only once


def _warn_no_config() -> None:
    """Emit the missing-configuration warning at most once per process."""
    global _warned_no_config
    if not _warned_no_config:
        logger.warning(
            "Supabase credentials not configured "
            "(SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY missing). "
            "All DB calls will return empty/None gracefully."
        )
        _warned_no_config = True


def get_client():  # -> supabase.Client | None
    """Return the shared Supabase client, initialising it on first call.

    Returns
    -------
    supabase.Client | None
        A configured client instance, or ``None`` when credentials are
        absent or the ``supabase`` package is unavailable.
    """
    global _client

    if _client is not None:
        return _client

    url = os.environ.get("SUPABASE_URL", "").strip()
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()

    if not url or not key:
        _warn_no_config()
        return None

    try:
        from supabase import create_client  # type: ignore[import]

        _client = create_client(url, key)
        logger.info("Supabase client initialised (url=%s).", url)
        return _client
    except Exception as exc:  # noqa: BLE001
        logger.error("Failed to create Supabase client: %s", exc)
        return None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _ok(client) -> bool:
    """Return ``True`` when *client* is a usable Supabase client."""
    return client is not None


def _safe_data(result: Any) -> list[dict]:
    """Extract the ``.data`` list from a Supabase response, or ``[]``."""
    try:
        data = result.data
        if data is None:
            return []
        # .single() returns a dict, not a list — wrap it
        if isinstance(data, dict):
            return [data]
        return data
    except Exception:  # noqa: BLE001
        return []


def _first(result: Any) -> dict | None:
    """Return the first element of a Supabase response, or ``None``."""
    rows = _safe_data(result)
    return rows[0] if rows else None


# ---------------------------------------------------------------------------
# Brand profiles
# ---------------------------------------------------------------------------


def upsert_brand_profile(user_id: str, data: dict) -> dict:
    """Create or update the brand profile for *user_id*.

    Parameters
    ----------
    user_id:
        UUID of the authenticated user.
    data:
        Arbitrary brand profile fields to store.  ``user_id`` is merged in
        automatically.

    Returns
    -------
    dict
        The upserted row as returned by Supabase, or ``{}`` on failure.
    """
    client = get_client()
    if not _ok(client):
        return {}

    payload = {**data, "user_id": user_id}
    try:
        result = (
            client.table("brand_profiles")
            .upsert(payload, on_conflict="user_id")
            .execute()
        )
        row = _first(result)
        logger.info("upsert_brand_profile user_id=%s ok=%s", user_id, bool(row))
        return row or {}
    except Exception as exc:  # noqa: BLE001
        logger.error("upsert_brand_profile error: %s", exc)
        return {}


def get_brand_profile(user_id: str) -> dict | None:
    """Fetch the brand profile for *user_id*.

    Parameters
    ----------
    user_id:
        UUID of the authenticated user.

    Returns
    -------
    dict | None
        The brand profile row, or ``None`` when not found or on error.
    """
    client = get_client()
    if not _ok(client):
        return None

    try:
        result = (
            client.table("brand_profiles")
            .select("*")
            .eq("user_id", user_id)
            .single()
            .execute()
        )
        return _first(result)
    except Exception as exc:  # noqa: BLE001
        logger.error("get_brand_profile error: %s", exc)
        return None


# ---------------------------------------------------------------------------
# Projects
# ---------------------------------------------------------------------------


def create_project(user_id: str, data: dict) -> dict:
    """Insert a new project row for *user_id*.

    Parameters
    ----------
    user_id:
        UUID of the owner.
    data:
        Project fields (title, description, …).

    Returns
    -------
    dict
        The created row, or ``{}`` on failure.
    """
    client = get_client()
    if not _ok(client):
        return {}

    payload = {**data, "user_id": user_id}
    try:
        result = client.table("projects").insert(payload).execute()
        row = _first(result)
        logger.info("create_project user_id=%s id=%s", user_id, (row or {}).get("id"))
        return row or {}
    except Exception as exc:  # noqa: BLE001
        logger.error("create_project error: %s", exc)
        return {}


def update_project(project_id: str, data: dict) -> dict:
    """Patch an existing project.

    Parameters
    ----------
    project_id:
        UUID of the project to update.
    data:
        Fields to update.

    Returns
    -------
    dict
        The updated row, or ``{}`` on failure.
    """
    client = get_client()
    if not _ok(client):
        return {}

    try:
        result = (
            client.table("projects")
            .update(data)
            .eq("id", project_id)
            .execute()
        )
        row = _first(result)
        logger.info("update_project id=%s ok=%s", project_id, bool(row))
        return row or {}
    except Exception as exc:  # noqa: BLE001
        logger.error("update_project error: %s", exc)
        return {}


def get_projects(user_id: str, limit: int = 20) -> list[dict]:
    """Return up to *limit* projects owned by *user_id*, newest first.

    Parameters
    ----------
    user_id:
        UUID of the owner.
    limit:
        Maximum number of rows to return (default: ``20``).

    Returns
    -------
    list[dict]
        List of project rows, or ``[]`` on error / no credentials.
    """
    client = get_client()
    if not _ok(client):
        return []

    try:
        result = (
            client.table("projects")
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return _safe_data(result)
    except Exception as exc:  # noqa: BLE001
        logger.error("get_projects error: %s", exc)
        return []


def get_project(project_id: str) -> dict | None:
    """Fetch a single project by its UUID.

    Parameters
    ----------
    project_id:
        UUID of the project.

    Returns
    -------
    dict | None
        The project row, or ``None`` when not found or on error.
    """
    client = get_client()
    if not _ok(client):
        return None

    try:
        result = (
            client.table("projects")
            .select("*")
            .eq("id", project_id)
            .single()
            .execute()
        )
        return _first(result)
    except Exception as exc:  # noqa: BLE001
        logger.error("get_project error: %s", exc)
        return None


# ---------------------------------------------------------------------------
# Content items
# ---------------------------------------------------------------------------


def create_content_item(data: dict) -> dict:
    """Insert a new content item.

    Parameters
    ----------
    data:
        Content item fields (project_id, type, body, …).

    Returns
    -------
    dict
        The created row, or ``{}`` on failure.
    """
    client = get_client()
    if not _ok(client):
        return {}

    try:
        result = client.table("content_items").insert(data).execute()
        row = _first(result)
        logger.info("create_content_item id=%s", (row or {}).get("id"))
        return row or {}
    except Exception as exc:  # noqa: BLE001
        logger.error("create_content_item error: %s", exc)
        return {}


def get_content_items(project_id: str) -> list[dict]:
    """Return all content items belonging to *project_id*.

    Parameters
    ----------
    project_id:
        UUID of the parent project.

    Returns
    -------
    list[dict]
        List of content item rows, ordered by creation time (ascending).
    """
    client = get_client()
    if not _ok(client):
        return []

    try:
        result = (
            client.table("content_items")
            .select("*")
            .eq("project_id", project_id)
            .order("created_at", desc=False)
            .execute()
        )
        return _safe_data(result)
    except Exception as exc:  # noqa: BLE001
        logger.error("get_content_items error: %s", exc)
        return []


# ---------------------------------------------------------------------------
# Agent runs
# ---------------------------------------------------------------------------


def create_agent_run(
    project_id: str,
    user_id: str,
    llm_provider: str,
) -> dict:
    """Create a new agent-run record.

    Parameters
    ----------
    project_id:
        UUID of the associated project.
    user_id:
        UUID of the user who triggered the run.
    llm_provider:
        Name of the LLM provider used (``"groq"``, ``"gemini"``, ``"mock"``).

    Returns
    -------
    dict
        The created row, or ``{}`` on failure.
    """
    client = get_client()
    if not _ok(client):
        return {}

    payload = {
        "project_id": project_id,
        "user_id": user_id,
        "llm_provider": llm_provider,
        "status": "running",
    }
    try:
        result = client.table("agent_runs").insert(payload).execute()
        row = _first(result)
        logger.info("create_agent_run id=%s", (row or {}).get("id"))
        return row or {}
    except Exception as exc:  # noqa: BLE001
        logger.error("create_agent_run error: %s", exc)
        return {}


def update_agent_run(run_id: str, data: dict) -> dict:
    """Patch an existing agent-run record.

    Parameters
    ----------
    run_id:
        UUID of the agent run to update.
    data:
        Fields to update (e.g. ``{"status": "done", "output": {...}}``).

    Returns
    -------
    dict
        The updated row, or ``{}`` on failure.
    """
    client = get_client()
    if not _ok(client):
        return {}

    try:
        result = (
            client.table("agent_runs")
            .update(data)
            .eq("id", run_id)
            .execute()
        )
        row = _first(result)
        logger.info("update_agent_run id=%s ok=%s", run_id, bool(row))
        return row or {}
    except Exception as exc:  # noqa: BLE001
        logger.error("update_agent_run error: %s", exc)
        return {}


# ---------------------------------------------------------------------------
# Drafts & calendar
# ---------------------------------------------------------------------------


def list_drafts(platform: str = "all", status: str = "all") -> list[dict] | None:
    """Return drafts, optionally filtered by platform and/or status.

    Returns ``None`` when Supabase is unavailable or the query fails so the
    caller can fall back to local JSON storage instead of silently hiding data.
    """
    client = get_client()
    if not _ok(client):
        return None

    try:
        query = client.table("drafts").select("*").order("created_at", desc=True)
        if platform and platform != "all":
            query = query.eq("platform", platform)
        if status and status != "all":
            query = query.eq("status", status)
        return _safe_data(query.execute())
    except Exception as exc:  # noqa: BLE001
        logger.error("list_drafts error: %s", exc)
        return None


def create_draft(data: dict) -> dict:
    """Insert a new draft row and return it (``{}`` on failure)."""
    client = get_client()
    if not _ok(client):
        return {}

    try:
        result = client.table("drafts").insert(data).execute()
        row = _first(result)
        logger.info("create_draft id=%s", (row or {}).get("id"))
        return row or {}
    except Exception as exc:  # noqa: BLE001
        logger.error("create_draft error: %s", exc)
        return {}


def update_draft(draft_id: str, data: dict) -> dict:
    """Patch a draft row and return it (``{}`` on failure)."""
    client = get_client()
    if not _ok(client):
        return {}

    try:
        result = (
            client.table("drafts")
            .update(data)
            .eq("id", draft_id)
            .execute()
        )
        row = _first(result)
        return row or {}
    except Exception as exc:  # noqa: BLE001
        logger.error("update_draft error: %s", exc)
        return {}


def delete_draft(draft_id: str) -> bool:
    """Delete a draft row. Returns ``True`` when a row was removed."""
    client = get_client()
    if not _ok(client):
        return False

    try:
        result = client.table("drafts").delete().eq("id", draft_id).execute()
        rows = _safe_data(result)
        return len(rows) > 0
    except Exception as exc:  # noqa: BLE001
        logger.error("delete_draft error: %s", exc)
        return False
