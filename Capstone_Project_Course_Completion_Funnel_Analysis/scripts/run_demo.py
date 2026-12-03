"""End-to-end CLI showcase for the Course Completion Funnel Analysis prototype."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Course Completion Funnel Analysis & AI Funnel Assistant Demo"
    )
    parser.add_argument(
        "--dataset",
        choices=("sample", "full"),
        default="sample",
        help="Use lightweight stratified sample_data/ or full OULAD Dataset/.",
    )
    parser.add_argument(
        "--cohort",
        choices=("active_at_start", "all_registered"),
        default="active_at_start",
        help="Denominator scope for Stage 1 Enrolled.",
    )
    parser.add_argument(
        "--window",
        choices=("normalized_pct", "calendar_days"),
        default="normalized_pct",
        help="Cohort window alignment mode across variable-length courses.",
    )
    parser.add_argument(
        "--ungated",
        action="store_true",
        help="Disable strict monotonic stage gating (exposes out-of-order/banked jumps).",
    )
    parser.add_argument(
        "--api-mode",
        choices=("off", "mock", "gemini", "openai"),
        default="mock",
        help="Optional AI API integration mode alongside the Rule-Based assistant.",
    )
    parser.add_argument(
        "--learner-pref",
        default="oucontent",
        help="Learner preferred VLE activity type for Rule-Based activity ranking.",
    )
    parser.add_argument(
        "--previous-score",
        type=float,
        default=36.0,
        help="Example prior assessment score (0-100) to demonstrate rule-based remediation.",
    )
    parser.add_argument(
        "--prior-attempts",
        type=int,
        default=1,
        help="Number of previous module attempts for rule-based risk escalation.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Directory to write generated charts, Markdown report, and JSON summary.",
    )
    parser.add_argument(
        "--force-rebuild",
        action="store_true",
        help="Force recomputing the cached learner funnel CSV from raw OULAD tables.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    data_dir = PROJECT_ROOT / ("sample_data" if args.dataset == "sample" else "Dataset")
    cache_path = PROJECT_ROOT / "artifacts" / f"learner_funnel_{args.dataset}.csv"
    out_dir = args.output_dir or (PROJECT_ROOT / "reports" / args.dataset)

    print("=" * 78)
    print(f"COURSE COMPLETION FUNNEL ANALYSIS | dataset={args.dataset.upper()} ({data_dir.name}/)")
    print("=" * 78)

    df = build_learner_funnel_dataset(
        data_dir=data_dir,
        cache_path=cache_path,
        force_rebuild=args.force_rebuild,
    )

    config = FunnelConfig(
        cohort_scope=args.cohort,
        window_mode=args.window,
        enforce_monotonic_gating=not args.ungated,
    )

    stages = compute_funnel(df, config)
    audit = compute_data_quality_audit(df, config)
    sensitivity_df = compare_denominator_and_window_specs(df)
    module_segs = compute_segmented_funnel(df, "code_module", config)
    intake_segs = compute_segmented_funnel(df, "intake_season", config)
    edu_segs = compute_segmented_funnel(df, "highest_education", config)
    activity_lift_df = compute_vle_activity_lift(df, config)

    assistant_report = run_hybrid_funnel_assistant(
        stages=stages,
        module_segments=module_segs,
        edu_segments=edu_segs,
        activity_lift_df=activity_lift_df,
        config=config,
        api_provider=args.api_mode,
        learner_preference=args.learner_pref,
        satisfied_prereqs={"enrolled", "vle_activated"},
        previous_score=args.previous_score,
        prior_attempts=args.prior_attempts,
    )

    outputs = generate_full_report(
        df=df,
        config=config,
        stages=stages,
        audit=audit,
        sensitivity_df=sensitivity_df,
        module_segments=module_segs,
        intake_segments=intake_segs,
        edu_segments=edu_segs,
        activity_lift_df=activity_lift_df,
        assistant_report=assistant_report,
        output_dir=out_dir,
    )

    print("\n[1] DATA QUALITY & DENOMINATOR AUDIT")
    print(
        f"  Enrollments: {audit.total_enrollments:,} | Unique Students: {audit.unique_students:,} | "
        f"Pre-start drops: {audit.pre_start_unregistrations:,} | "
        f"Banked rows: {audit.banked_assessment_rows:,} | "
        f"Out-of-order completers gated out: {audit.out_of_order_milestone_learners:,}"
    )

    print("\n[2] 6-STAGE FUNNEL CONVERSION")
    for st in stages:
        print(
            f"  {st.stage_label:<45} n={st.count:>6,}  "
            f"top={st.top_of_funnel_rate*100:>5.1f}% "
            f"[{st.top_ci_low*100:>4.1f}-{st.top_ci_high*100:>4.1f}%]  "
            f"step={st.step_to_step_rate*100:>5.1f}%  drop={st.drop_off_count:>6,}"
        )

    print("\n[3] DENOMINATOR & WINDOW SENSITIVITY")
    print(sensitivity_df.to_string(index=False))

    print("\n[4] AI FUNNEL ASSISTANT - DISENGAGEMENT SUMMARY")
    for bullet in assistant_report.disengagement_summary:
        print(f"  * {bullet}")

    print(
        f"\n[5] RULE-BASED ACTIVITY RANKING (pref={args.learner_pref}, "
        f"prev_score={args.previous_score}, prior_attempts={args.prior_attempts})"
    )
    for rec in assistant_report.ranked_recommendations[:3]:
        rules = ", ".join(f"{t.rule_id}({t.weight_delta:+.2f})" for t in rec.triggered_rules)
        print(f"  #{rec.rank} {rec.title} [score={rec.score:.2f}] -> Rules: {rules}")

    print("\n[6] TESTABLE A/B HYPOTHESES")
    for hyp in assistant_report.hypotheses:
        print(
            f"  {hyp.hypothesis_id} ({hyp.target_segment}): {hyp.intervention} "
            f"| base={hyp.baseline_rate*100:.1f}% +{hyp.expected_lift_pp:.1f}pp "
            f"| n={hyp.required_sample_per_arm:,}/arm"
        )

    if assistant_report.api_comparison is not None:
        comp = assistant_report.api_comparison
        print("\n[7] API-INTEGRATED BASELINE COMPARISON & UNCERTAINTY")
        print(
            f"  Provider={comp.provider} ({comp.model}) | Agreement={comp.numerical_agreement_score:.2f} | "
            f"Fallback={comp.used_fallback}"
        )
        print(f"  Summary: {comp.api_summary}")
        if comp.discrepancies:
            print(f"  Discrepancies: {comp.discrepancies}")

    print("\n[8] ARTIFACTS GENERATED")
    for name, path in outputs.items():
        print(f"  - {name}: {path}")


if __name__ == "__main__":
    main()
