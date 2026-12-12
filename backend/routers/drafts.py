"""
CreatorPulse AI - Calendar & Drafts Router
--------------------------------------------
Manages saved post drafts, ideation items, and scheduled publications.

Storage: uses Supabase (``drafts`` table) when SUPABASE_URL /
SUPABASE_SERVICE_ROLE_KEY are configured; otherwise falls back to the
local JSON store via ``data_access``.
"""

from fastapi import APIRouter, Query, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from backend.services import data_access, db

router = APIRouter(prefix="/api/drafts", tags=["Drafts & Calendar"])

class DraftCreateRequest(BaseModel):
    platform: str = Field(..., example="youtube")
    title: str = Field(..., example="5 Secrets to Clean Code")
    status: str = Field("idea", example="idea")
    scheduled_date: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    language: str = Field("English")
    hook: Optional[str] = None
    content_payload: Optional[Dict[str, Any]] = None

class DraftUpdateRequest(BaseModel):
    title: Optional[str] = None
    status: Optional[str] = None
    scheduled_date: Optional[str] = None
    tags: Optional[List[str]] = None
    language: Optional[str] = None
    hook: Optional[str] = None
    content_payload: Optional[Dict[str, Any]] = None


def _use_supabase() -> bool:
    return db.get_client() is not None


def _normalize_draft(draft: dict) -> dict:
    """Expose a consistent ``draft_id`` for both Supabase and JSON rows."""
    row = dict(draft)
    row["draft_id"] = row.get("draft_id") or row.get("id")
    return row


def _json_response(drafts: list[dict]) -> dict:
    return {
        "metadata": data_access.get_system_metadata(),
        "total": len(drafts),
        "drafts": [_normalize_draft(draft) for draft in drafts],
    }


@router.get("")
def get_drafts(platform: Optional[str] = Query("all"), status: Optional[str] = Query("all")):
    if _use_supabase():
        drafts = db.list_drafts(platform=platform or "all", status=status or "all")
        if drafts is not None:
            return _json_response(drafts)
    return _json_response(data_access.get_drafts(platform=platform or "all", status=status or "all"))


@router.post("")
def create_draft(req: DraftCreateRequest):
    draft_dict = req.model_dump()
    if _use_supabase():
        saved = db.create_draft(draft_dict)
        if saved:
            return _normalize_draft(saved)
    return _normalize_draft(data_access.save_draft(draft_dict))


@router.put("/{draft_id}")
def update_draft(draft_id: str, req: DraftUpdateRequest):
    updates = {k: v for k, v in req.model_dump().items() if v is not None}
    updated = None
    if _use_supabase():
        updated = db.update_draft(draft_id, updates)
    if not updated:
        updated = data_access.update_draft(draft_id, updates)
    if not updated:
        raise HTTPException(status_code=404, detail="Draft not found")
    return _normalize_draft(updated)


@router.delete("/{draft_id}")
def delete_draft(draft_id: str):
    success = False
    if _use_supabase():
        success = db.delete_draft(draft_id)
    if not success:
        success = data_access.delete_draft(draft_id)
    if not success:
        raise HTTPException(status_code=404, detail="Draft not found")
    return {"success": True, "deleted_id": draft_id}
