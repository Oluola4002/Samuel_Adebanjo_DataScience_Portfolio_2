"""Build standardized learner event logs and cohort-aligned funnel datasets from OULAD."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

CORE_ACTIVITY_TYPES: tuple[str, ...] = (
    "oucontent",
    "quiz",
    "forumng",
    "subpage",
    "resource",
    "url",
    "homepage",
)
SUBSTANTIVE_ACTIVITY_TYPES: tuple[str, ...] = (
    "oucontent",
    "quiz",
    "forumng",
    "subpage",
    "resource",
    "url",
)

REQUIRED_OULAD_FILES: tuple[str, ...] = (
    "courses.csv",
    "assessments.csv",
    "vle.csv",
    "studentInfo.csv",
    "studentRegistration.csv",
    "studentAssessment.csv",
    "studentVle.csv",
)


def validate_data_dir(data_dir: Path | str) -> Path:
    """Validate that required OULAD CSV files exist in `data_dir`."""
    root = Path(data_dir)
    if not root.exists():
        raise FileNotFoundError(f"Dataset directory does not exist: {root}")
    missing = [name for name in REQUIRED_OULAD_FILES if not (root / name).exists()]
    if missing:
        raise FileNotFoundError(
            f"Missing required OULAD files in {root}: {', '.join(missing)}"
        )
    return root


def _read_csv(path: Path, **kwargs) -> pd.DataFrame:
    return pd.read_csv(path, na_values=["?", "NA", ""], keep_default_na=True, **kwargs)


def _add_enrollment_key(df: pd.DataFrame) -> pd.Series:
    return (
        df["code_module"].astype(str)
        + "_"
        + df["code_presentation"].astype(str)
        + "_"
        + df["id_student"].astype(str)
    )


def _band_credits(credits: pd.Series) -> pd.Series:
    bins = [-1, 60, 120, 10_000]
    labels = ["<=60 credits", "61-120 credits", ">120 credits"]
    return pd.cut(credits.fillna(60), bins=bins, labels=labels).astype(str)


def _band_prev_attempts(attempts: pd.Series) -> pd.Series:
    vals = attempts.fillna(0).astype(int)
    return np.where(vals == 0, "0 (First attempt)", np.where(vals == 1, "1 repeat", "2+ repeats"))


def _aggregate_assessments(
    base_enrollments: pd.DataFrame,
    assessments: pd.DataFrame,
    student_assessment: pd.DataFrame,
) -> pd.DataFrame:
    """Aggregate student assessment events into non-banked vs banked learner metrics."""
    ass_meta = assessments[
        ["id_assessment", "code_module", "code_presentation", "assessment_type", "date", "weight"]
    ].rename(columns={"date": "due_day"})

    sa = student_assessment.merge(ass_meta, on="id_assessment", how="left")
    sa = sa.merge(
        base_enrollments[
            ["code_module", "code_presentation", "id_student", "learner_course_id", "module_presentation_length"]
        ],
        on=["code_module", "code_presentation", "id_student"],
        how="inner",
    )

    sa["is_banked_bool"] = sa["is_banked"].fillna(0).astype(int) == 1
    sa["submit_pct"] = sa["date_submitted"] / sa["module_presentation_length"]

    # Banked summary (kept separate so it never silently inflates active milestones)
    banked_counts = (
        sa[sa["is_banked_bool"]]
        .groupby("learner_course_id")
        .size()
        .rename("n_assessments_banked")
    )

    # Active (non-banked) assessments
    active = sa[~sa["is_banked_bool"]].copy()
    if active.empty:
        out = pd.DataFrame({"learner_course_id": base_enrollments["learner_course_id"]})
        out["n_assessments_nonbanked"] = 0
        out["n_assessments_banked"] = out["learner_course_id"].map(banked_counts).fillna(0).astype(int)
        for col in (
            "first_assessment_day",
            "first_assessment_pct",
            "last_assessment_day",
            "last_assessment_pct",
            "early_assessment_score",
            "mean_assessment_score",
            "weighted_assessment_score",
        ):
            out[col] = np.nan
        for col in (
            "early_assessment_submitted_pct",
            "early_assessment_submitted_day",
            "mid_assessment_submitted_pct",
            "late_assessment_submitted_pct",
            "failed_early_assessment",
        ):
            out[col] = False
        return out

    active["weighted_points"] = active["score"].fillna(0.0) * active["weight"].fillna(0.0)
    active["valid_weight"] = np.where(active["score"].notna(), active["weight"].fillna(0.0), 0.0)
    active["is_early_pct"] = active["submit_pct"] <= 0.30
    active["is_early_day"] = active["date_submitted"] <= 75
    active["is_mid_pct"] = active["submit_pct"] >= 0.45
    active["is_late_pct"] = active["submit_pct"] >= 0.70

    agg = active.groupby("learner_course_id").agg(
        n_assessments_nonbanked=("id_assessment", "count"),
        first_assessment_day=("date_submitted", "min"),
        first_assessment_pct=("submit_pct", "min"),
        last_assessment_day=("date_submitted", "max"),
        last_assessment_pct=("submit_pct", "max"),
        mean_assessment_score=("score", "mean"),
        total_weighted_points=("weighted_points", "sum"),
        total_valid_weight=("valid_weight", "sum"),
        early_assessment_submitted_pct=("is_early_pct", "any"),
        early_assessment_submitted_day=("is_early_day", "any"),
        mid_assessment_submitted_pct=("is_mid_pct", "any"),
        late_assessment_submitted_pct=("is_late_pct", "any"),
    )

    agg["weighted_assessment_score"] = np.where(
        agg["total_valid_weight"] > 0,
        agg["total_weighted_points"] / agg["total_valid_weight"],
        np.nan,
    )
    agg = agg.drop(columns=["total_weighted_points", "total_valid_weight"])

    early_scores = (
        active[active["is_early_pct"]]
        .groupby("learner_course_id")["score"]
        .mean()
        .rename("early_assessment_score")
    )

    out = pd.DataFrame({"learner_course_id": base_enrollments["learner_course_id"]})
    out = out.merge(agg, on="learner_course_id", how="left")
    out = out.merge(early_scores, on="learner_course_id", how="left")
    out["n_assessments_nonbanked"] = out["n_assessments_nonbanked"].fillna(0).astype(int)
    out["n_assessments_banked"] = out["learner_course_id"].map(banked_counts).fillna(0).astype(int)
    for col in (
        "early_assessment_submitted_pct",
        "early_assessment_submitted_day",
        "mid_assessment_submitted_pct",
        "late_assessment_submitted_pct",
    ):
        out[col] = out[col].fillna(False).astype(bool)
    out["failed_early_assessment"] = (
        out["early_assessment_submitted_pct"] & (out["early_assessment_score"] < 40.0)
    ).fillna(False)
    return out


def _aggregate_vle_streaming(
    data_dir: Path,
    base_enrollments: pd.DataFrame,
    vle: pd.DataFrame,
    chunksize: int = 500_000,
) -> pd.DataFrame:
    """Stream `studentVle.csv` in chunks to aggregate learner VLE metrics safely."""
    vle_map = vle[["code_module", "code_presentation", "id_site", "activity_type"]].drop_duplicates()
    course_lengths = base_enrollments[
        ["code_module", "code_presentation", "module_presentation_length"]
    ].drop_duplicates()
    valid_ids = set(base_enrollments["learner_course_id"])

    sum_cols = [
        "total_vle_clicks",
        "vle_clicks_onboarding_day",
        "vle_clicks_onboarding_pct",
        "vle_active_mid_pct",
        "vle_active_mid_day",
        "vle_active_late_pct",
        "vle_active_late_day",
        *(f"clicks_{act}" for act in CORE_ACTIVITY_TYPES),
        "clicks_other",
    ]
    accum_sums: pd.DataFrame | None = None
    first_day_series: pd.Series | None = None
    last_day_series: pd.Series | None = None

    day_pair_frames: list[pd.DataFrame] = []
    early_pct_day_frames: list[pd.DataFrame] = []
    early_day_day_frames: list[pd.DataFrame] = []
    onboard_day_frames: list[pd.DataFrame] = []
    onboard_pct_frames: list[pd.DataFrame] = []

    reader: Iterable[pd.DataFrame] = pd.read_csv(
        data_dir / "studentVle.csv",
        na_values=["?", "NA", ""],
        chunksize=chunksize,
        dtype={
            "code_module": "string",
            "code_presentation": "string",
            "id_student": "int64",
            "id_site": "int64",
            "date": "float64",
            "sum_click": "float64",
        },
    )

    for chunk in reader:
        chunk["learner_course_id"] = (
            chunk["code_module"].astype(str)
            + "_"
            + chunk["code_presentation"].astype(str)
            + "_"
            + chunk["id_student"].astype(str)
        )
        chunk = chunk[chunk["learner_course_id"].isin(valid_ids)]
        if chunk.empty:
            continue

        chunk = chunk.merge(
            course_lengths, on=["code_module", "code_presentation"], how="left"
        )
        chunk = chunk.merge(
            vle_map, on=["code_module", "code_presentation", "id_site"], how="left"
        )
        chunk["activity_type"] = chunk["activity_type"].fillna("other")
        chunk["progress_pct"] = chunk["date"] / chunk["module_presentation_length"]
        clicks = chunk["sum_click"].fillna(0.0)

        chunk["total_vle_clicks"] = clicks
        chunk["vle_clicks_onboarding_day"] = np.where(chunk["date"] <= 14, clicks, 0.0)
        chunk["vle_clicks_onboarding_pct"] = np.where(chunk["progress_pct"] <= 0.08, clicks, 0.0)
        chunk["vle_active_mid_pct"] = (chunk["progress_pct"] >= 0.45).astype(int)
        chunk["vle_active_mid_day"] = (chunk["date"] >= 115).astype(int)
        chunk["vle_active_late_pct"] = (chunk["progress_pct"] >= 0.70).astype(int)
        chunk["vle_active_late_day"] = (chunk["date"] >= 180).astype(int)

        is_core = chunk["activity_type"].isin(CORE_ACTIVITY_TYPES)
        for act in CORE_ACTIVITY_TYPES:
            chunk[f"clicks_{act}"] = np.where(chunk["activity_type"] == act, clicks, 0.0)
        chunk["clicks_other"] = np.where(~is_core, clicks, 0.0)

        chunk_sums = chunk.groupby("learner_course_id")[sum_cols].sum()
        accum_sums = chunk_sums if accum_sums is None else accum_sums.add(chunk_sums, fill_value=0.0)

        chunk_min_day = chunk.groupby("learner_course_id")["date"].min()
        chunk_max_day = chunk.groupby("learner_course_id")["date"].max()
        first_day_series = (
            chunk_min_day
            if first_day_series is None
            else pd.concat([first_day_series, chunk_min_day]).groupby(level=0).min()
        )
        last_day_series = (
            chunk_max_day
            if last_day_series is None
            else pd.concat([last_day_series, chunk_max_day]).groupby(level=0).max()
        )

        # Unique active-day pairs (exact deduplication across chunks)
        day_pair_frames.append(chunk[["learner_course_id", "date"]].drop_duplicates())
        early_pct_mask = chunk["progress_pct"] <= 0.30
        if early_pct_mask.any():
            early_pct_day_frames.append(
                chunk.loc[early_pct_mask, ["learner_course_id", "date"]].drop_duplicates()
            )
        early_day_mask = chunk["date"] <= 75
        if early_day_mask.any():
            early_day_day_frames.append(
                chunk.loc[early_day_mask, ["learner_course_id", "date"]].drop_duplicates()
            )
        onboard_mask = chunk["date"] <= 14
        if onboard_mask.any():
            onboard_day_frames.append(
                chunk.loc[onboard_mask, ["learner_course_id", "date"]].drop_duplicates()
            )
        onboard_pct_mask = chunk["progress_pct"] <= 0.08
        if onboard_pct_mask.any():
            onboard_pct_frames.append(
                chunk.loc[onboard_pct_mask, ["learner_course_id", "date"]].drop_duplicates()
            )

    out = pd.DataFrame({"learner_course_id": base_enrollments["learner_course_id"]})
    if accum_sums is None:
        for col in sum_cols:
            out[col] = 0.0
        out["active_vle_days"] = 0
        out["vle_days_onboarding"] = 0
        out["vle_days_onboarding_pct"] = 0
        out["vle_days_early_pct"] = 0
        out["vle_days_early_day"] = 0
        out["first_vle_day"] = np.nan
        out["last_vle_day"] = np.nan
        out["preferred_activity_type"] = "none"
        return out

    accum_sums = accum_sums.reset_index()
    out = out.merge(accum_sums, on="learner_course_id", how="left")
    for col in sum_cols:
        out[col] = out[col].fillna(0.0)
    for flag_col in (
        "vle_active_mid_pct",
        "vle_active_mid_day",
        "vle_active_late_pct",
        "vle_active_late_day",
    ):
        out[flag_col] = out[flag_col] > 0

    def _count_unique_days(frames: list[pd.DataFrame], col_name: str) -> pd.Series:
        if not frames:
            return pd.Series(dtype="int64", name=col_name)
        combined = pd.concat(frames, ignore_index=True).drop_duplicates()
        return combined.groupby("learner_course_id").size().rename(col_name)

    for frames, col_name in (
        (day_pair_frames, "active_vle_days"),
        (onboard_day_frames, "vle_days_onboarding"),
        (onboard_pct_frames, "vle_days_onboarding_pct"),
        (early_pct_day_frames, "vle_days_early_pct"),
        (early_day_day_frames, "vle_days_early_day"),
    ):
        counts = _count_unique_days(frames, col_name)
        out[col_name] = out["learner_course_id"].map(counts).fillna(0).astype(int)

    out["first_vle_day"] = out["learner_course_id"].map(first_day_series)
    out["last_vle_day"] = out["learner_course_id"].map(last_day_series)
    out.loc[out["total_vle_clicks"] == 0, ["first_vle_day", "last_vle_day"]] = np.nan

    # Determine each learner's top substantive learning activity type
    sub_cols = [f"clicks_{act}" for act in SUBSTANTIVE_ACTIVITY_TYPES]
    sub_matrix = out[sub_cols].to_numpy()
    best_idx = sub_matrix.argmax(axis=1)
    best_val = sub_matrix.max(axis=1)
    out["preferred_activity_type"] = np.where(
        best_val > 0,
        np.array(SUBSTANTIVE_ACTIVITY_TYPES)[best_idx],
        "none",
    )
    return out


def build_learner_funnel_dataset(
    data_dir: Path | str,
    cache_path: Path | str | None = None,
    force_rebuild: bool = False,
    chunksize: int = 500_000,
) -> pd.DataFrame:
    """Build (or load cached) 1-row-per-enrollment learner funnel table from OULAD.

    Args:
        data_dir: Path containing OULAD CSV files.
        cache_path: Optional CSV path to read/write the compiled learner table.
        force_rebuild: If True, recompute even when `cache_path` already exists.
        chunksize: Chunk size for streaming `studentVle.csv`.

    Returns:
        DataFrame keyed by `learner_course_id` containing segment attributes,
        registration/withdrawal timing, VLE engagement metrics, and assessments.
    """
    if cache_path is not None and not force_rebuild and Path(cache_path).exists():
        return pd.read_csv(cache_path)

    root = validate_data_dir(data_dir)
    courses = _read_csv(root / "courses.csv")
    info = _read_csv(root / "studentInfo.csv")
    reg = _read_csv(root / "studentRegistration.csv")
    assessments = _read_csv(root / "assessments.csv")
    student_assessment = _read_csv(root / "studentAssessment.csv")
    vle = _read_csv(root / "vle.csv")

    base = info.merge(
        reg,
        on=["code_module", "code_presentation", "id_student"],
        how="outer",
    )
    base = base.merge(courses, on=["code_module", "code_presentation"], how="left")
    base["learner_course_id"] = _add_enrollment_key(base)
    base["intake_season"] = np.where(
        base["code_presentation"].astype(str).str.endswith("B"),
        "B (Feb)",
        "J (Oct)",
    )

    # Clean missing categorical segments explicitly
    for cat_col in ("gender", "region", "highest_education", "imd_band", "age_band", "disability"):
        base[cat_col] = base[cat_col].fillna("Unknown").astype(str)

    base["prev_attempts_band"] = _band_prev_attempts(base["num_of_prev_attempts"])
    base["credits_band"] = _band_credits(base["studied_credits"])

    # Data-quality & denominator audit flags
    base["has_missing_reg_date"] = base["date_registration"].isna()
    base["pre_start_unreg"] = base["date_unregistration"].notna() & (base["date_unregistration"] < 0)
    base["unreg_mismatch_flag"] = (
        (base["final_result"] == "Withdrawn") & base["date_unregistration"].isna()
    ) | ((base["final_result"] != "Withdrawn") & base["date_unregistration"].notna())
    base["unreg_pct"] = base["date_unregistration"] / base["module_presentation_length"]

    ass_features = _aggregate_assessments(base, assessments, student_assessment)
    vle_features = _aggregate_vle_streaming(root, base, vle, chunksize=chunksize)

    merged = base.merge(ass_features, on="learner_course_id", how="left")
    merged = merged.merge(vle_features, on="learner_course_id", how="left")

    merged["first_vle_pct"] = merged["first_vle_day"] / merged["module_presentation_length"]
    merged["last_vle_pct"] = merged["last_vle_day"] / merged["module_presentation_length"]

    if cache_path is not None:
        out_path = Path(cache_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        merged.to_csv(out_path, index=False)

    return merged


def build_standardized_event_log(
    data_dir: Path | str,
    max_vle_chunks: int | None = None,
    chunksize: int = 250_000,
) -> pd.DataFrame:
    """Build a unified chronological event log across registration, VLE, assessments, and outcomes.

    Intended for inspecting event-level schemas on `sample_data/` or bounded slices
    of the full dataset.
    """
    root = validate_data_dir(data_dir)
    courses = _read_csv(root / "courses.csv")
    info = _read_csv(root / "studentInfo.csv")
    reg = _read_csv(root / "studentRegistration.csv")
    assessments = _read_csv(root / "assessments.csv")
    student_assessment = _read_csv(root / "studentAssessment.csv")
    vle = _read_csv(root / "vle.csv")

    base = info[["code_module", "code_presentation", "id_student", "final_result"]].merge(
        reg, on=["code_module", "code_presentation", "id_student"], how="outer"
    )
    base = base.merge(courses, on=["code_module", "code_presentation"], how="left")
    base["learner_course_id"] = _add_enrollment_key(base)

    frames: list[pd.DataFrame] = []

    # 1. Enrollment events
    enrolled = base[
        ["learner_course_id", "code_module", "code_presentation", "id_student", "date_registration", "module_presentation_length"]
    ].copy()
    enrolled["event_day"] = enrolled["date_registration"].fillna(0.0)
    enrolled["progress_pct"] = enrolled["event_day"] / enrolled["module_presentation_length"]
    enrolled["event_type"] = "enrolled"
    enrolled["activity_type"] = None
    enrolled["assessment_type"] = None
    enrolled["is_banked"] = False
    enrolled["score"] = np.nan
    enrolled["weight"] = np.nan
    enrolled["sum_click"] = 0
    frames.append(
        enrolled[
            [
                "learner_course_id",
                "code_module",
                "code_presentation",
                "id_student",
                "event_day",
                "progress_pct",
                "event_type",
                "activity_type",
                "assessment_type",
                "is_banked",
                "score",
                "weight",
                "sum_click",
            ]
        ]
    )

    # 2. Assessment submission events
    sa = student_assessment.merge(
        assessments[["id_assessment", "code_module", "code_presentation", "assessment_type", "weight"]],
        on="id_assessment",
        how="left",
    ).merge(courses, on=["code_module", "code_presentation"], how="left")
    sa["learner_course_id"] = _add_enrollment_key(sa)
    sa["event_day"] = sa["date_submitted"].astype(float)
    sa["progress_pct"] = sa["event_day"] / sa["module_presentation_length"]
    sa["event_type"] = "assessment_submitted"
    sa["activity_type"] = None
    sa["is_banked"] = sa["is_banked"].fillna(0).astype(int) == 1
    sa["sum_click"] = 0
    frames.append(
        sa[
            [
                "learner_course_id",
                "code_module",
                "code_presentation",
                "id_student",
                "event_day",
                "progress_pct",
                "event_type",
                "activity_type",
                "assessment_type",
                "is_banked",
                "score",
                "weight",
                "sum_click",
            ]
        ]
    )

    # 3. Unregistration events
    unreg = base[base["date_unregistration"].notna()].copy()
    if not unreg.empty:
        unreg["event_day"] = unreg["date_unregistration"].astype(float)
        unreg["progress_pct"] = unreg["event_day"] / unreg["module_presentation_length"]
        unreg["event_type"] = "unregistered"
        unreg["activity_type"] = None
        unreg["assessment_type"] = None
        unreg["is_banked"] = False
        unreg["score"] = np.nan
        unreg["weight"] = np.nan
        unreg["sum_click"] = 0
        frames.append(
            unreg[
                [
                    "learner_course_id",
                    "code_module",
                    "code_presentation",
                    "id_student",
                    "event_day",
                    "progress_pct",
                    "event_type",
                    "activity_type",
                    "assessment_type",
                    "is_banked",
                    "score",
                    "weight",
                    "sum_click",
                ]
            ]
        )

    # 4. VLE daily activity events (aggregated per learner_course_id, day, activity_type)
    vle_map = vle[["code_module", "code_presentation", "id_site", "activity_type"]].drop_duplicates()
    vle_parts: list[pd.DataFrame] = []
    vle_reader = pd.read_csv(
        root / "studentVle.csv",
        na_values=["?", "NA", ""],
        chunksize=chunksize,
    )
    for idx, chunk in enumerate(vle_reader):
        if max_vle_chunks is not None and idx >= max_vle_chunks:
            break
        chunk = chunk.merge(vle_map, on=["code_module", "code_presentation", "id_site"], how="left")
        chunk["activity_type"] = chunk["activity_type"].fillna("other")
        grouped = (
            chunk.groupby(
                ["code_module", "code_presentation", "id_student", "date", "activity_type"],
                as_index=False,
            )["sum_click"]
            .sum()
        )
        vle_parts.append(grouped)

    if vle_parts:
        vle_events = pd.concat(vle_parts, ignore_index=True)
        vle_events = (
            vle_events.groupby(
                ["code_module", "code_presentation", "id_student", "date", "activity_type"],
                as_index=False,
            )["sum_click"]
            .sum()
        )
        vle_events = vle_events.merge(courses, on=["code_module", "code_presentation"], how="left")
        vle_events["learner_course_id"] = _add_enrollment_key(vle_events)
        vle_events["event_day"] = vle_events["date"].astype(float)
        vle_events["progress_pct"] = vle_events["event_day"] / vle_events["module_presentation_length"]
        vle_events["event_type"] = "vle_interaction"
        vle_events["assessment_type"] = None
        vle_events["is_banked"] = False
        vle_events["score"] = np.nan
        vle_events["weight"] = np.nan
        frames.append(
            vle_events[
                [
                    "learner_course_id",
                    "code_module",
                    "code_presentation",
                    "id_student",
                    "event_day",
                    "progress_pct",
                    "event_type",
                    "activity_type",
                    "assessment_type",
                    "is_banked",
                    "score",
                    "weight",
                    "sum_click",
                ]
            ]
        )

    # 5. Course outcome events
    outcomes = base.copy()
    outcomes["event_day"] = outcomes["module_presentation_length"].astype(float)
    outcomes["progress_pct"] = 1.0
    outcomes["event_type"] = np.where(
        outcomes["final_result"].isin(["Pass", "Distinction"]),
        "course_completed",
        "course_ended_" + outcomes["final_result"].fillna("unknown").str.lower(),
    )
    outcomes["activity_type"] = None
    outcomes["assessment_type"] = None
    outcomes["is_banked"] = False
    outcomes["score"] = np.nan
    outcomes["weight"] = np.nan
    outcomes["sum_click"] = 0
    frames.append(
        outcomes[
            [
                "learner_course_id",
                "code_module",
                "code_presentation",
                "id_student",
                "event_day",
                "progress_pct",
                "event_type",
                "activity_type",
                "assessment_type",
                "is_banked",
                "score",
                "weight",
                "sum_click",
            ]
        ]
    )

    event_log = pd.concat(frames, ignore_index=True)
    event_log = event_log.sort_values(
        ["code_module", "code_presentation", "id_student", "event_day", "event_type"]
    ).reset_index(drop=True)
    return event_log
