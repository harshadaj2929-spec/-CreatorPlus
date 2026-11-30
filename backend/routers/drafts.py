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


@router.get("")
def get_drafts(platform: Optional[str] = Query("all"), status: Optional[str] = Query("all")):
    if _use_supabase():
        drafts = db.list_drafts(platform=platform or "all", status=status or "all")
    else:
        drafts = data_access.get_drafts(platform=platform or "all", status=status or "all")
    return {
        "metadata": data_access.get_system_metadata(),
        "total": len(drafts),
        "drafts": drafts
    }


@router.post("")
def create_draft(req: DraftCreateRequest):
    draft_dict = req.model_dump()
    if _use_supabase():
        saved = db.create_draft(draft_dict)
        if not saved:
            raise HTTPException(status_code=502, detail="Failed to save draft to database")
        return saved
    return data_access.save_draft(draft_dict)


@router.put("/{draft_id}")
def update_draft(draft_id: str, req: DraftUpdateRequest):
    updates = {k: v for k, v in req.model_dump().items() if v is not None}
    if _use_supabase():
        updated = db.update_draft(draft_id, updates)
    else:
        updated = data_access.update_draft(draft_id, updates)
    if not updated:
        raise HTTPException(status_code=404, detail="Draft not found")
    return updated


@router.delete("/{draft_id}")
def delete_draft(draft_id: str):
    if _use_supabase():
        success = db.delete_draft(draft_id)
    else:
        success = data_access.delete_draft(draft_id)
    if not success:
        raise HTTPException(status_code=404, detail="Draft not found")
    return {"success": True, "deleted_id": draft_id}
