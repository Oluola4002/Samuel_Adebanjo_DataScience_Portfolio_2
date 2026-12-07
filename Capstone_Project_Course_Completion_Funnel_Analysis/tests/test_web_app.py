"""Tests for the Vercel / Flask interactive web entrypoint (`app.py`)."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app import app  # noqa: E402


def test_web_routes_and_api() -> None:
    client = app.test_client()

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.get_json()["status"] == "ok"

    home = client.get("/")
    assert home.status_code == 200
    assert b"Course Completion Funnel Analysis" in home.data
    assert b'font-family: "Times New Roman", Times, serif;' in home.data
    assert b"button, input, select, textarea { font-family: inherit; }" in home.data

    for ds in ("full", "sample"):
        summary = client.get(f"/api/summary?dataset={ds}")
        assert summary.status_code == 200
        data = summary.get_json()
        assert len(data["stages"]) == 6
        assert len(data["sensitivity"]) == 4
        assert len(data["vle_activity_lift"]) >= 5

        fig = client.get(f"/figures/{ds}/01_overall_funnel_and_denominators.png")
        assert fig.status_code == 200
        assert fig.content_type.startswith("image/png")

    bad_fig = client.get("/figures/full/../../secret.txt")
    assert bad_fig.status_code == 404

    recs = client.post(
        "/api/assistant",
        json={
            "dataset": "full",
            "learner_preference": "quiz",
            "previous_score": 32,
            "prior_attempts": 1,
            "satisfied_prereqs": ["enrolled", "vle_activated", "early_assessment_attempted"],
        },
    )
    assert recs.status_code == 200
    rec_json = recs.get_json()
    assert len(rec_json["ranked_recommendations"]) == 5
    assert rec_json["ranked_recommendations"][0]["rank"] == 1
