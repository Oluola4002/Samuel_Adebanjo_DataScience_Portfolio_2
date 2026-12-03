"""End-to-end integration test for funnel report and visualization generation."""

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
    generate_full_report,
    run_hybrid_funnel_assistant,
)


def test_end_to_end_report_generation(mini_oulad_dir: Path, tmp_path: Path) -> None:
    df = build_learner_funnel_dataset(mini_oulad_dir)
    cfg = FunnelConfig(min_segment_sample=2)

    stages = compute_funnel(df, cfg)
    audit = compute_data_quality_audit(df, cfg)
    sensitivity_df = compare_denominator_and_window_specs(df)
    mod_segs = compute_segmented_funnel(df, "code_module", cfg)
    intake_segs = compute_segmented_funnel(df, "intake_season", cfg)
    edu_segs = compute_segmented_funnel(df, "highest_education", cfg)
    lift_df = compute_vle_activity_lift(df, cfg)
    assistant = run_hybrid_funnel_assistant(
        stages=stages,
        module_segments=mod_segs,
        edu_segments=edu_segs,
        activity_lift_df=lift_df,
        config=cfg,
        api_provider="mock",
    )

    outputs = generate_full_report(
        df=df,
        config=cfg,
        stages=stages,
        audit=audit,
        sensitivity_df=sensitivity_df,
        module_segments=mod_segs,
        intake_segments=intake_segs,
        edu_segments=edu_segs,
        activity_lift_df=lift_df,
        assistant_report=assistant,
        output_dir=tmp_path / "reports",
    )

    for key, path in outputs.items():
        assert path.exists(), f"Missing artifact {key}: {path}"
        assert path.stat().st_size > 0, f"Empty artifact {key}: {path}"
