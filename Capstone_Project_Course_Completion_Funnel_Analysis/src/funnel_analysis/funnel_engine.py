"""Core stage conversion, denominator consistency, cohort window, and segmentation engine."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from .event_builder import CORE_ACTIVITY_TYPES
from .models import (
    STAGE_ORDER,
    DataQualityAudit,
    FunnelConfig,
    FunnelStageResult,
    SegmentMetrics,
)


def wilson_confidence_interval(
    successes: int,
    total: int,
    z: float = 1.959963984540054,
) -> tuple[float, float]:
    """Compute a 95% Wilson score confidence interval for a binomial proportion."""
    if total <= 0:
        return (0.0, 0.0)
    p = max(0.0, min(1.0, successes / total))
    z2 = z * z
    denom = 1.0 + z2 / total
    center = (p + z2 / (2.0 * total)) / denom
    half_width = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * total)) / total)) / denom
    return (max(0.0, center - half_width), min(1.0, center + half_width))


def filter_cohort(df: pd.DataFrame, config: FunnelConfig) -> pd.DataFrame:
    """Filter enrollments according to the configured cohort denominator scope."""
    if config.cohort_scope == "active_at_start":
        mask = ~df["pre_start_unreg"].fillna(False).astype(bool)
        return df.loc[mask].copy()
    if config.cohort_scope == "all_registered":
        return df.copy()
    raise ValueError(f"Unsupported cohort_scope: {config.cohort_scope}")


def assign_funnel_stages(
    df: pd.DataFrame,
    config: FunnelConfig | None = None,
) -> pd.DataFrame:
    """Assign raw and (optionally gated) stage flags using consistent cohort windows."""
    cfg = config or FunnelConfig()
    cohort = filter_cohort(df, cfg)

    if cohort.empty:
        for _, (key, _) in enumerate(STAGE_ORDER):
            cohort[f"raw_{key}"] = pd.Series(dtype=bool)
            cohort[f"stage_{key}"] = pd.Series(dtype=bool)
        return cohort

    raw_enrolled = pd.Series(True, index=cohort.index, dtype=bool)
    not_pre_start = ~cohort["pre_start_unreg"].fillna(False).astype(bool)

    if cfg.window_mode == "normalized_pct":
        raw_activated = not_pre_start & (cohort["vle_clicks_onboarding_pct"].fillna(0) > 0)
        vle_early_ok = cohort["vle_days_early_pct"].fillna(0) >= cfg.min_early_vle_days
        ass_early_ok = cohort["early_assessment_submitted_pct"].fillna(False).astype(bool)
        if cfg.include_banked_assessments:
            ass_early_ok = ass_early_ok | (cohort["n_assessments_banked"].fillna(0) > 0)
        raw_early_engaged = not_pre_start & vle_early_ok & ass_early_ok

        mid_active = cohort["vle_active_mid_pct"].fillna(False).astype(bool) | cohort[
            "mid_assessment_submitted_pct"
        ].fillna(False).astype(bool)
        mid_not_unreg = cohort["unreg_pct"].isna() | (cohort["unreg_pct"] >= cfg.mid_min_pct)
        raw_mid_retained = not_pre_start & mid_active & mid_not_unreg

        late_active = cohort["vle_active_late_pct"].fillna(False).astype(bool) | cohort[
            "late_assessment_submitted_pct"
        ].fillna(False).astype(bool)
        late_not_unreg = cohort["unreg_pct"].isna() | (cohort["unreg_pct"] >= cfg.late_min_pct)
        raw_late_retained = not_pre_start & late_active & late_not_unreg
    elif cfg.window_mode == "calendar_days":
        raw_activated = not_pre_start & (cohort["vle_clicks_onboarding_day"].fillna(0) > 0)
        vle_early_ok = cohort["vle_days_early_day"].fillna(0) >= cfg.min_early_vle_days
        ass_early_ok = cohort["early_assessment_submitted_day"].fillna(False).astype(bool)
        if cfg.include_banked_assessments:
            ass_early_ok = ass_early_ok | (cohort["n_assessments_banked"].fillna(0) > 0)
        raw_early_engaged = not_pre_start & vle_early_ok & ass_early_ok

        mid_active = cohort["vle_active_mid_day"].fillna(False).astype(bool) | (
            cohort["last_assessment_day"].fillna(-999) >= cfg.mid_min_day
        )
        mid_not_unreg = cohort["date_unregistration"].isna() | (
            cohort["date_unregistration"] >= cfg.mid_min_day
        )
        raw_mid_retained = not_pre_start & mid_active & mid_not_unreg

        late_active = cohort["vle_active_late_day"].fillna(False).astype(bool) | (
            cohort["last_assessment_day"].fillna(-999) >= cfg.late_min_day
        )
        late_not_unreg = cohort["date_unregistration"].isna() | (
            cohort["date_unregistration"] >= cfg.late_min_day
        )
        raw_late_retained = not_pre_start & late_active & late_not_unreg
    else:
        raise ValueError(f"Unsupported window_mode: {cfg.window_mode}")

    raw_completed = cohort["final_result"].isin(["Pass", "Distinction"])

    raw_map = {
        "enrolled": raw_enrolled,
        "activated": raw_activated,
        "early_engaged": raw_early_engaged,
        "mid_retained": raw_mid_retained,
        "late_retained": raw_late_retained,
        "completed": raw_completed,
    }
    for key, _ in STAGE_ORDER:
        cohort[f"raw_{key}"] = raw_map[key].astype(bool)

    if cfg.enforce_monotonic_gating:
        prev = cohort["raw_enrolled"]
        for key, _ in STAGE_ORDER:
            gated = prev & cohort[f"raw_{key}"]
            cohort[f"stage_{key}"] = gated
            prev = gated
    else:
        for key, _ in STAGE_ORDER:
            cohort[f"stage_{key}"] = cohort[f"raw_{key}"]

    # Track exact highest stage reached (for drop-off timing diagnostics)
    stage_cols = [f"stage_{k}" for k, _ in STAGE_ORDER]
    cohort["furthest_stage_num"] = cohort[stage_cols].sum(axis=1)
    return cohort


def compute_funnel(
    df: pd.DataFrame,
    config: FunnelConfig | None = None,
) -> list[FunnelStageResult]:
    """Compute stage counts, top-of-funnel retention, step-to-step conversion, and Wilson CIs."""
    cfg = config or FunnelConfig()
    staged = assign_funnel_stages(df, cfg)
    cohort_size = int(len(staged))
    results: list[FunnelStageResult] = []

    prev_count = cohort_size
    for idx, (key, label) in enumerate(STAGE_ORDER, start=1):
        count = int(staged[f"stage_{key}"].sum()) if cohort_size > 0 else 0
        top_rate = (count / cohort_size) if cohort_size > 0 else 0.0
        top_low, top_high = wilson_confidence_interval(count, cohort_size)

        if idx == 1:
            step_rate = 1.0 if cohort_size > 0 else 0.0
            step_low, step_high = (1.0, 1.0) if cohort_size > 0 else (0.0, 0.0)
            drop_count = 0
            drop_pct = 0.0
        else:
            step_rate = (count / prev_count) if prev_count > 0 else 0.0
            step_low, step_high = wilson_confidence_interval(count, prev_count)
            drop_count = prev_count - count
            drop_pct = (drop_count / prev_count) if prev_count > 0 else 0.0

        results.append(
            FunnelStageResult(
                stage_order=idx,
                stage_key=key,
                stage_label=label,
                count=count,
                cohort_size=cohort_size,
                top_of_funnel_rate=top_rate,
                top_ci_low=top_low,
                top_ci_high=top_high,
                step_to_step_rate=step_rate,
                step_ci_low=step_low,
                step_ci_high=step_high,
                drop_off_count=drop_count,
                drop_off_pct_of_prev=drop_pct,
            )
        )
        prev_count = count

    return results


def compute_data_quality_audit(
    df: pd.DataFrame,
    config: FunnelConfig | None = None,
) -> DataQualityAudit:
    """Quantify denominator traps and out-of-order milestone edge cases in the dataset."""
    cfg = config or FunnelConfig()
    staged = assign_funnel_stages(df, cfg)

    total_enrollments = int(len(df))
    unique_students = int(df["id_student"].nunique()) if total_enrollments > 0 else 0
    multi_course = total_enrollments - unique_students

    raw_completed = staged["raw_completed"] if not staged.empty else pd.Series(dtype=bool)
    gated_completed = staged["stage_completed"] if not staged.empty else pd.Series(dtype=bool)
    out_of_order = int((raw_completed & ~gated_completed).sum()) if cfg.enforce_monotonic_gating else 0

    return DataQualityAudit(
        total_enrollments=total_enrollments,
        unique_students=unique_students,
        multi_course_enrollments=multi_course,
        missing_registration_dates=int(df["has_missing_reg_date"].fillna(False).sum()),
        pre_start_unregistrations=int(df["pre_start_unreg"].fillna(False).sum()),
        withdrawn_without_unreg_date=int(
            ((df["final_result"] == "Withdrawn") & df["date_unregistration"].isna()).sum()
        ),
        unreg_date_without_withdrawn=int(
            ((df["final_result"] != "Withdrawn") & df["date_unregistration"].notna()).sum()
        ),
        banked_assessment_rows=int(df["n_assessments_banked"].fillna(0).sum()),
        learners_with_banked_assessments=int((df["n_assessments_banked"].fillna(0) > 0).sum()),
        zero_vle_click_enrollments=int((df["total_vle_clicks"].fillna(0) == 0).sum()),
        out_of_order_milestone_learners=out_of_order,
    )


def compute_segmented_funnel(
    df: pd.DataFrame,
    dimension: str,
    config: FunnelConfig | None = None,
) -> list[SegmentMetrics]:
    """Compute stage conversion & bottleneck diagnostics segmented by `dimension`."""
    cfg = config or FunnelConfig()
    if dimension not in df.columns:
        raise KeyError(f"Segmentation dimension '{dimension}' not found in dataset columns.")

    staged = assign_funnel_stages(df, cfg)
    segments: list[SegmentMetrics] = []

    for seg_val, grp in staged.groupby(dimension, dropna=False, sort=True):
        n = int(len(grp))
        stage_counts: dict[str, int] = {}
        stage_top_rates: dict[str, float] = {}
        stage_step_rates: dict[str, float] = {}

        prev_count = n
        biggest_drop_name = "None"
        biggest_drop_pct = -1.0
        prev_label = STAGE_ORDER[0][1]

        for idx, (key, label) in enumerate(STAGE_ORDER):
            c = int(grp[f"stage_{key}"].sum())
            stage_counts[key] = c
            stage_top_rates[key] = (c / n) if n > 0 else 0.0
            if idx == 0:
                stage_step_rates[key] = 1.0 if n > 0 else 0.0
            else:
                step_r = (c / prev_count) if prev_count > 0 else 0.0
                stage_step_rates[key] = step_r
                drop = 1.0 - step_r
                if prev_count > 0 and drop > biggest_drop_pct:
                    biggest_drop_pct = drop
                    biggest_drop_name = f"{prev_label} -> {label}"
            prev_count = c
            prev_label = label

        completed_count = stage_counts["completed"]
        comp_rate = (completed_count / n) if n > 0 else 0.0
        ci_low, ci_high = wilson_confidence_interval(completed_count, n)

        segments.append(
            SegmentMetrics(
                segment_dimension=dimension,
                segment_value=str(seg_val),
                cohort_size=n,
                low_sample_warning=(n < cfg.min_segment_sample),
                stage_counts=stage_counts,
                stage_top_rates=stage_top_rates,
                stage_step_rates=stage_step_rates,
                completion_rate=comp_rate,
                completion_ci_low=ci_low,
                completion_ci_high=ci_high,
                biggest_drop_transition=biggest_drop_name,
                biggest_drop_pct=max(0.0, biggest_drop_pct),
            )
        )

    return sorted(segments, key=lambda s: s.completion_rate)


def compare_denominator_and_window_specs(df: pd.DataFrame) -> pd.DataFrame:
    """Quantify how denominator, cohort window, and gating definitions change funnel rates."""
    specs = [
        (
            "Baseline (Active at Start + Normalized % + Gated)",
            FunnelConfig(
                cohort_scope="active_at_start",
                window_mode="normalized_pct",
                enforce_monotonic_gating=True,
            ),
        ),
        (
            "All Registered Denominator (Includes Pre-Start Drops)",
            FunnelConfig(
                cohort_scope="all_registered",
                window_mode="normalized_pct",
                enforce_monotonic_gating=True,
            ),
        ),
        (
            "Fixed Calendar-Day Windows (Day 14/75/115/180)",
            FunnelConfig(
                cohort_scope="active_at_start",
                window_mode="calendar_days",
                enforce_monotonic_gating=True,
            ),
        ),
        (
            "Ungated Milestones (Allows Out-of-Order / Banked)",
            FunnelConfig(
                cohort_scope="active_at_start",
                window_mode="normalized_pct",
                enforce_monotonic_gating=False,
            ),
        ),
    ]

    rows = []
    for name, cfg in specs:
        stages = compute_funnel(df, cfg)
        row = {
            "specification": name,
            "cohort_scope": cfg.cohort_scope,
            "window_mode": cfg.window_mode,
            "monotonic_gating": cfg.enforce_monotonic_gating,
            "denominator_n": stages[0].cohort_size,
        }
        for st in stages:
            row[f"{st.stage_key}_rate"] = round(st.top_of_funnel_rate * 100, 2)
        rows.append(row)
    return pd.DataFrame(rows)


def compute_vle_activity_lift(
    df: pd.DataFrame,
    config: FunnelConfig | None = None,
) -> pd.DataFrame:
    """Compare VLE activity-type engagement between Completers and Early Dropouts."""
    cfg = config or FunnelConfig()
    staged = assign_funnel_stages(df, cfg)
    if staged.empty:
        return pd.DataFrame()

    completers = staged[staged["stage_completed"]]
    early_dropouts = staged[~staged["stage_mid_retained"]]

    rows = []
    for act in CORE_ACTIVITY_TYPES:
        col = f"clicks_{act}"
        if col not in staged.columns:
            continue
        comp_mean = float(completers[col].mean()) if not completers.empty else 0.0
        drop_mean = float(early_dropouts[col].mean()) if not early_dropouts.empty else 0.0
        comp_active_share = float((completers[col] > 0).mean()) if not completers.empty else 0.0
        drop_active_share = (
            float((early_dropouts[col] > 0).mean()) if not early_dropouts.empty else 0.0
        )
        lift_ratio = comp_mean / max(drop_mean, 0.5)
        rows.append(
            {
                "activity_type": act,
                "completer_mean_clicks": round(comp_mean, 2),
                "early_dropout_mean_clicks": round(drop_mean, 2),
                "completer_usage_rate": round(comp_active_share, 4),
                "early_dropout_usage_rate": round(drop_active_share, 4),
                "click_lift_ratio": round(lift_ratio, 2),
            }
        )

    return pd.DataFrame(rows).sort_values("click_lift_ratio", ascending=False).reset_index(drop=True)
