"""
CreatorPulse AI — Content Router (legacy template generate, v1 compat)
-----------------------------------------------------------------------
POST /api/content/generate — template-based fallback (kept for demo mode)

Real content generation is now in /api/agents/run (Step 2).
The /api/content/tournament endpoint has been removed (prediction service gone).
"""

from fastapi import APIRouter
from pydantic import BaseModel, Field
from backend.services import content_generator, data_access

router = APIRouter(prefix="/api/content", tags=["Content"])


class GenerateContentRequest(BaseModel):
    platform: str = Field(..., example="youtube")
    topic: str = Field(..., example="System Design Principles")
    goal: str = Field("engagement", example="engagement")
    tone: str = Field("educational", example="educational")
    language: str = Field("English", example="English")


@router.post("/generate")
def generate_content(req: GenerateContentRequest):
    content = content_generator.generate_platform_content(
        platform=req.platform,
        topic=req.topic,
        goal=req.goal,
        tone=req.tone,
        language=req.language,
    )
    return {
        "metadata": data_access.get_system_metadata(),
        "content": content,
    }
