"""Tests for OULAD event dataset construction and caching."""

from __future__ import annotations

from pathlib import Path

import pytest

from funnel_analysis import (
    build_learner_funnel_dataset,
    build_standardized_event_log,
    validate_data_dir,
)


def test_validate_data_dir_missing_files(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        validate_data_dir(tmp_path)


def test_build_learner_funnel_dataset_and_cache(mini_oulad_dir: Path, tmp_path: Path) -> None:
    cache_file = tmp_path / "cache" / "funnel.csv"
    df = build_learner_funnel_dataset(mini_oulad_dir, cache_path=cache_file, chunksize=3)

    assert cache_file.exists()
    assert len(df) == 7
    assert df["learner_course_id"].nunique() == 7
    assert df["id_student"].nunique() == 6

    # Check banked vs non-banked assessment separation for student 4
    s4 = df.loc[df["id_student"] == 4].iloc[0]
    assert s4["n_assessments_banked"] == 1
    assert s4["n_assessments_nonbanked"] == 0
    assert s4["total_vle_clicks"] == 0
    assert s4["preferred_activity_type"] == "none"

    # Check pre-start unregistration flag on student 2
    s2 = df.loc[df["id_student"] == 2].iloc[0]
    assert bool(s2["pre_start_unreg"]) is True

    # Reload from cache
    df_cached = build_learner_funnel_dataset(mini_oulad_dir, cache_path=cache_file)
    assert len(df_cached) == len(df)


def test_build_standardized_event_log(mini_oulad_dir: Path) -> None:
    events = build_standardized_event_log(mini_oulad_dir, chunksize=5)
    assert not events.empty
    assert set(events["event_type"]).issuperset(
        {"enrolled", "vle_interaction", "assessment_submitted", "unregistered", "course_completed"}
    )
    # Banked assessment event preserves is_banked=True
    banked_rows = events[(events["event_type"] == "assessment_submitted") & (events["is_banked"])]
    assert len(banked_rows) == 1
    assert int(banked_rows.iloc[0]["id_student"]) == 4
