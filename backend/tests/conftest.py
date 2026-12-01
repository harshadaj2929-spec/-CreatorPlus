import os
import sys
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
os.environ.setdefault("ENABLE_IMAGES", "true")  # keep image routes in tests


@pytest.fixture(autouse=True)
def isolated_data_dir(tmp_path, monkeypatch):
    """Point all JSON storage at a temp dir — never touch real data/."""
    import backend.services.data_access as da
    monkeypatch.setattr(da, "DATA_DIR", str(tmp_path))
    # Seed minimal files the endpoints expect
    for name, payload in {
        "creators.json": [], "posts.json": [], "metric_snapshots.json": [],
        "trends.json": [], "comments.json": [], "predictions.json": [],
        "drafts.json": [], "settings.json": {}, "brand_profiles.json": {},
        "projects.json": [], "content_items.json": [], "agent_runs.json": [],
    }.items():
        (tmp_path / name).write_text(
            __import__("json").dumps(payload), encoding="utf-8"
        )
    yield tmp_path


@pytest.fixture()
def client():
    from fastapi.testclient import TestClient
    from backend.main import app
    return TestClient(app)
