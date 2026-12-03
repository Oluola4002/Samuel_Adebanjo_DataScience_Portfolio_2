"""Tests for denominator consistency, cohort windows, monotonic gating, and segmentation."""

from __future__ import annotations

from pathlib import Path

from funnel_analysis import (
    FunnelConfig,
    build_learner_funnel_dataset,
    compare_denominator_and_window_specs,
    compute_data_quality_audit,
    compute_funnel,
    compute_segmented_funnel,
    compute_vle_activity_lift,
    wilson_confidence_interval,
)


def test_wilson_ci_bounds() -> None:
    low0, high0 = wilson_confidence_interval(0, 100)
    assert 0.0 <= low0 < high0 < 0.05

    low1, high1 = wilson_confidence_interval(100, 100)
    assert 0.95 < low1 < high1 <= 1.0

    assert wilson_confidence_interval(0, 0) == (0.0, 0.0)


def test_denominator_scope_and_monotonic_gating(mini_oulad_dir: Path) -> None:
    df = build_learner_funnel_dataset(mini_oulad_dir)

    # active_at_start excludes student 2 (pre-start unregistration) -> cohort_size = 6
    stages_active = compute_funnel(
        df, FunnelConfig(cohort_scope="active_at_start", enforce_monotonic_gating=True)
    )
    assert stages_active[0].cohort_size == 6
    counts = [s.count for s in stages_active]
    assert counts == sorted(counts, reverse=True)
    # Student 1 (AAA) + Student 1 (BBB) pass via full gated path = 2
    assert stages_active[-1].count == 2

    # all_registered includes student 2 -> cohort_size = 7
    stages_all = compute_funnel(
        df, FunnelConfig(cohort_scope="all_registered", enforce_monotonic_gating=True)
    )
    assert stages_all[0].cohort_size == 7
    assert stages_all[-1].count == 2

    # Ungated exposes student 4 (banked Pass with 0 VLE clicks) -> 3 completed
    stages_ungated = compute_funnel(
        df, FunnelConfig(cohort_scope="active_at_start", enforce_monotonic_gating=False)
    )
    assert stages_ungated[-1].count == 3


def test_normalized_pct_vs_calendar_days_window(mini_oulad_dir: Path) -> None:
    df = build_learner_funnel_dataset(mini_oulad_dir)

    # Student 1 in BBB (300d) submits first TMA on day 82 (27.3% <= 30%, but > day 75)
    norm_stages = compute_funnel(
        df, FunnelConfig(cohort_scope="active_at_start", window_mode="normalized_pct")
    )
    cal_stages = compute_funnel(
        df, FunnelConfig(cohort_scope="active_at_start", window_mode="calendar_days")
    )

    # Stage 3 Early Momentum is higher under normalized_pct (4 vs 3)
    assert norm_stages[2].count == 4
    assert cal_stages[2].count == 3


def test_data_quality_audit_and_segmentation(mini_oulad_dir: Path) -> None:
    df = build_learner_funnel_dataset(mini_oulad_dir)
    audit = compute_data_quality_audit(df, FunnelConfig())

    assert audit.total_enrollments == 7
    assert audit.unique_students == 6
    assert audit.multi_course_enrollments == 1
    assert audit.missing_registration_dates == 1
    assert audit.pre_start_unregistrations == 1
    assert audit.withdrawn_without_unreg_date == 1
    assert audit.banked_assessment_rows == 1
    assert audit.out_of_order_milestone_learners == 1

    segs = compute_segmented_funnel(df, "code_module", FunnelConfig(min_segment_sample=10))
    assert len(segs) == 2
    assert all(s.low_sample_warning for s in segs)

    sensitivity = compare_denominator_and_window_specs(df)
    assert len(sensitivity) == 4
    assert set(sensitivity["denominator_n"]) == {6, 7}

    lift_df = compute_vle_activity_lift(df)
    assert not lift_df.empty
