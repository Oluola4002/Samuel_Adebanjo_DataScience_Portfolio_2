"""Tests for the Hybrid AI Funnel Assistant (Rule-Based + API Comparison)."""

from __future__ import annotations

from pathlib import Path

from funnel_analysis import (
    FunnelConfig,
    RuleBasedFunnelAssistant,
    build_approved_project_inputs,
    build_learner_funnel_dataset,
    compare_api_with_baseline,
    compute_funnel,
    compute_segmented_funnel,
    compute_vle_activity_lift,
    run_hybrid_funnel_assistant,
)


def test_rule_based_ranking_preferences_prereqs_and_scores(mini_oulad_dir: Path) -> None:
    df = build_learner_funnel_dataset(mini_oulad_dir)
    cfg = FunnelConfig(min_segment_sample=2)
    stages = compute_funnel(df, cfg)
    lift_df = compute_vle_activity_lift(df, cfg)

    assistant = RuleBasedFunnelAssistant()

    # Learner with low early score (32 < 40) + resource preference + early_assessment_attempted
    recs_remedial = assistant.rank_activities(
        stages=stages,
        activity_lift_df=lift_df,
        learner_preference="resource",
        satisfied_prereqs={"enrolled", "vle_activated", "early_assessment_attempted"},
        previous_score=32.0,
        prior_attempts=1,
    )
    assert recs_remedial
    top = recs_remedial[0]
    assert top.rank == 1
    rule_ids = {t.rule_id for t in top.triggered_rules}
    assert "R04" in rule_ids  # Low previous assessment remediation triggered
    assert "R03" in rule_ids  # Prerequisites satisfied

    # Learner missing early_assessment_attempted gets R03_PENALTY on mid/late items
    recs_new = assistant.rank_activities(
        stages=stages,
        activity_lift_df=lift_df,
        learner_preference="quiz",
        satisfied_prereqs={"enrolled", "vle_activated"},
        previous_score=None,
    )
    mid_peer = next(r for r in recs_new if r.activity_id == "ACT_FORUM_PEER_POD")
    assert any(t.rule_id == "R03_PENALTY" for t in mid_peer.triggered_rules)


def test_approved_inputs_contain_no_pii(mini_oulad_dir: Path) -> None:
    df = build_learner_funnel_dataset(mini_oulad_dir)
    cfg = FunnelConfig(min_segment_sample=2)
    stages = compute_funnel(df, cfg)
    mod_segs = compute_segmented_funnel(df, "code_module", cfg)
    edu_segs = compute_segmented_funnel(df, "highest_education", cfg)
    lift_df = compute_vle_activity_lift(df, cfg)

    payload = build_approved_project_inputs(stages, mod_segs, edu_segs, lift_df, cfg)
    serialized = str(payload)
    assert "id_student" not in serialized
    assert "learner_course_id" not in serialized


def test_hybrid_assistant_mock_api_and_discrepancy_detection(mini_oulad_dir: Path) -> None:
    df = build_learner_funnel_dataset(mini_oulad_dir)
    cfg = FunnelConfig(min_segment_sample=2)
    stages = compute_funnel(df, cfg)
    mod_segs = compute_segmented_funnel(df, "code_module", cfg)
    edu_segs = compute_segmented_funnel(df, "highest_education", cfg)
    lift_df = compute_vle_activity_lift(df, cfg)

    report = run_hybrid_funnel_assistant(
        stages=stages,
        module_segments=mod_segs,
        edu_segments=edu_segs,
        activity_lift_df=lift_df,
        config=cfg,
        api_provider="mock",
    )
    assert report.api_comparison is not None
    assert report.api_comparison.numerical_agreement_score == 1.0
    assert report.hypotheses
    assert all(h.required_sample_per_arm > 0 for h in report.hypotheses)

    # Deliberately feed inaccurate AI text to verify baseline discrepancy detector
    bad_comp = compare_api_with_baseline(
        provider="test",
        model="bad-model",
        api_summary="Overall completion is 92.0% and everyone drops at Stage X.",
        api_hypotheses=["Do something."],
        stages=stages,
        uncertainty_notes=report.uncertainty_notes,
    )
    assert bad_comp.numerical_agreement_score < 0.5
    assert len(bad_comp.discrepancies) >= 2
