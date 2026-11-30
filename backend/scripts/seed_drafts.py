"""
Seed 5 realistic demo drafts scheduled across the current month.

NOT run automatically. Execute manually:

    python -m backend.scripts.seed_drafts

Uses the same storage path as the app (Supabase when configured,
otherwise the local JSON store). Safe to run multiple times — it
appends new drafts each run.
"""

from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

# Make ``backend`` importable when run as a script from repo root.
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.services import data_access, db  # noqa: E402

DEMO_DRAFTS = [
    {
        "platform": "youtube",
        "title": "I Tried 5 AI Tools for a Week — Here's What Actually Worked",
        "status": "scheduled",
        "offset": 2,
        "tags": ["ai-tools", "creator-economy", "productivity"],
        "hook": "The one AI tool I can't live without anymore (and it's free).",
    },
    {
        "platform": "instagram",
        "title": "5 Hooks That Stop the Scroll (Steal These)",
        "status": "drafted",
        "offset": 5,
        "tags": ["hooks", "reels", "social-media"],
        "hook": "Your first 3 seconds decide everything.",
    },
    {
        "platform": "linkedin",
        "title": "Why Most Creators Burn Out — And the System That Fixes It",
        "status": "drafted",
        "offset": 9,
        "tags": ["creator-burnout", "systems", "productivity"],
        "hook": "I was posting daily for 2 years. Then I built this.",
    },
    {
        "platform": "x",
        "title": "Thread: How to Repurpose 1 Video Into 14 Pieces of Content",
        "status": "idea",
        "offset": 13,
        "tags": ["repurposing", "content-strategy", "twitter"],
        "hook": "1 long video → 3 reels + 2 LinkedIn posts + 5 tweets + captions.",
    },
    {
        "platform": "youtube",
        "title": "The AI Thumbnail Formula That Doubled My CTR",
        "status": "scheduled",
        "offset": 18,
        "tags": ["thumbnails", "ctr", "youtube-growth"],
        "hook": "CTR went from 4% to 9% after I changed ONE thing.",
    },
]


def main() -> None:
    today = date.today()
    created = []
    for item in DEMO_DRAFTS:
        scheduled = today + timedelta(days=item.pop("offset"))
        payload = {
            **item,
            "scheduled_date": scheduled.isoformat(),
            "language": "English",
            "content_payload": {"seed": True, "demo": True},
        }
        use_supabase = db.get_client() is not None
        saved = db.create_draft(payload) if use_supabase else data_access.save_draft(payload)
        if not saved:
            print(f"  ! failed to save: {item['title']}")
            continue
        created.append(saved.get("draft_id") or saved.get("id"))
        print(f"  + {saved.get('title', '?')}  ({scheduled})  [{saved.get('draft_id') or saved.get('id')}]")
    print(f"\nSeeded {len(created)} demo drafts.")


if __name__ == "__main__":
    main()
