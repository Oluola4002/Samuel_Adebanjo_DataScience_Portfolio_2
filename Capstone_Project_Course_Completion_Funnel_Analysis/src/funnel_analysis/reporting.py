"""Funnel visualization and structured report generation (Matplotlib + Markdown + JSON)."""

from __future__ import annotations

import json
import textwrap
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .funnel_engine import assign_funnel_stages
from .models import (
    STAGE_ORDER,
    AssistantReport,
    DataQualityAudit,
    FunnelConfig,
    FunnelStageResult,
    SegmentMetrics,
)

PALETTE = {
    "navy": "#1B365D",
    "teal": "#008080",
    "sky": "#3B82F6",
    "amber": "#D97706",
    "coral": "#DC2626",
    "slate": "#64748B",
    "emerald": "#059669",
    "bg": "#F8FAFC",
}


def _df_to_markdown(df: pd.DataFrame) -> str:
    """Format a DataFrame as a GitHub-flavored Markdown table without external dependencies."""
    if df.empty:
        return "_No rows._"
    cols = [str(c) for c in df.columns]
    header = "| " + " | ".join(cols) + " |"
    sep = "| " + " | ".join("---" for _ in cols) + " |"
    rows = [
        "| " + " | ".join(str(val) for val in row) + " |"
        for row in df.itertuples(index=False, name=None)
    ]
    return "\n".join([header, sep, *rows])


def _apply_clean_style(ax: plt.Axes, grid_axis: str = "x") -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis=grid_axis, linestyle="--", alpha=0.35, color="#94A3B8")
    ax.set_axisbelow(True)


def plot_overall_funnel_and_denominators(
    stages: list[FunnelStageResult],
    sensitivity_df: pd.DataFrame,
    out_path: Path,
) -> Path:
    """Plot the 6-stage conversion funnel alongside denominator/window sensitivity."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6), dpi=160)
    fig.patch.set_facecolor("white")

    # Left: 6-stage funnel with top-of-funnel % and Wilson CIs
    labels = [s.stage_label for s in stages][::-1]
    rates = [s.top_of_funnel_rate * 100 for s in stages][::-1]
    counts = [s.count for s in stages][::-1]
    step_rates = [s.step_to_step_rate * 100 for s in stages][::-1]
    err_low = [max(0.0, (s.top_of_funnel_rate - s.top_ci_low) * 100) for s in stages][::-1]
    err_high = [max(0.0, (s.top_ci_high - s.top_of_funnel_rate) * 100) for s in stages][::-1]

    colors = [PALETTE["emerald"], PALETTE["teal"], PALETTE["sky"], "#2563EB", "#1E40AF", PALETTE["navy"]]
    y_pos = np.arange(len(labels))
    bars = ax1.barh(
        y_pos,
        rates,
        xerr=[err_low, err_high],
        color=colors,
        alpha=0.9,
        capsize=3,
        edgecolor="#0F172A",
        linewidth=0.6,
    )
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(labels, fontsize=9.5, fontweight="normal")
    ax1.set_xlim(0, 152)
    ax1.set_xlabel("Share of Initial Cohort (%)", fontsize=10, fontweight="bold")
    ax1.set_title("Course Completion Funnel (with 95% Wilson CI)", fontsize=11.5, fontweight="bold")
    _apply_clean_style(ax1, "x")

    for bar, cnt, r, eh, sr, idx in zip(bars, counts, rates, err_high, step_rates, range(len(bars))):
        step_txt = "" if idx == len(bars) - 1 else f" | step: {sr:.1f}%"
        ax1.text(
            r + eh + 1.8,
            bar.get_y() + bar.get_height() / 2,
            f"{r:.1f}% ({cnt:,}{step_txt})",
            va="center",
            ha="left",
            fontsize=8.5,
            color="#0F172A",
            fontweight="bold",
        )

    # Right: Sensitivity across denominator and window choices
    stage_keys = [k for k, _ in STAGE_ORDER[1:]]
    short_labels = ["Activated", "Early\nMomentum", "Mid\nRetained", "Late\nRetained", "Completed"]
    x = np.arange(len(stage_keys))
    line_styles = [
        (PALETTE["navy"], "-", "o"),
        (PALETTE["coral"], "--", "s"),
        (PALETTE["amber"], "-.", "^"),
        (PALETTE["teal"], ":", "D"),
    ]
    for idx, (_, row) in enumerate(sensitivity_df.iterrows()):
        vals = [row[f"{k}_rate"] for k in stage_keys]
        col, ls, mk = line_styles[idx % len(line_styles)]
        ax2.plot(
            x,
            vals,
            color=col,
            linestyle=ls,
            marker=mk,
            linewidth=2.0,
            markersize=6,
            label=row["specification"],
        )

    ax2.set_xticks(x)
    ax2.set_xticklabels(short_labels, fontsize=9.5)
    ax2.set_ylim(0, 105)
    ax2.set_ylabel("Conversion Rate (% of Cohort)", fontsize=10, fontweight="bold")
    ax2.set_title("Sensitivity to Denominator & Window Definitions", fontsize=11.5, fontweight="bold")
    _apply_clean_style(ax2, "y")
    ax2.legend(loc="upper right", fontsize=8, frameon=True, facecolor="white", edgecolor="#CBD5E1")

    fig.tight_layout(pad=2.0)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)
    return out_path


def plot_module_and_intake_segmentation(
    module_segments: list[SegmentMetrics],
    intake_segments: list[SegmentMetrics],
    out_path: Path,
) -> Path:
    """Plot course-module conversion heatmap and Feb ('B') vs Oct ('J') intake curves."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5.8), dpi=160)
    fig.patch.set_facecolor("white")

    mods_sorted = sorted(module_segments, key=lambda m: m.segment_value)
    stage_keys = [k for k, _ in STAGE_ORDER[1:]]
    col_labels = ["Activated", "Early", "Mid", "Late", "Completed"]

    matrix = np.array(
        [[m.stage_top_rates[k] * 100 for k in stage_keys] for m in mods_sorted],
        dtype=float,
    )
    row_labels = [f"{m.segment_value} (n={m.cohort_size:,})" for m in mods_sorted]

    im = ax1.imshow(matrix, cmap="YlGnBu", vmin=0, vmax=100, aspect="auto")
    ax1.set_xticks(np.arange(len(col_labels)))
    ax1.set_xticklabels(col_labels, fontsize=9.5, fontweight="bold")
    ax1.set_yticks(np.arange(len(row_labels)))
    ax1.set_yticklabels(row_labels, fontsize=9.5)
    ax1.set_title("Stage Retention (%) by Course Module", fontsize=11.5, fontweight="bold")

    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            val = matrix[i, j]
            txt_color = "white" if val > 55 else "#0F172A"
            ax1.text(j, i, f"{val:.1f}%", ha="center", va="center", color=txt_color, fontsize=8.8, fontweight="bold")

    cbar = fig.colorbar(im, ax=ax1, fraction=0.046, pad=0.04)
    cbar.set_label("Cohort Retention (%)", fontsize=9)

    # Right: Intake season comparison
    x = np.arange(len(STAGE_ORDER))
    x_labels = ["Enrolled", "Activated", "Early", "Mid", "Late", "Completed"]
    intake_colors = [PALETTE["sky"], PALETTE["amber"], PALETTE["teal"]]

    for idx, seg in enumerate(sorted(intake_segments, key=lambda s: s.segment_value)):
        vals = [seg.stage_top_rates[k] * 100 for k, _ in STAGE_ORDER]
        col = intake_colors[idx % len(intake_colors)]
        y_offset = -12 if idx == 0 else 7
        ax2.plot(
            x,
            vals,
            marker="o",
            linewidth=2.3,
            color=col,
            label=f"{seg.segment_value} (n={seg.cohort_size:,}, Comp: {seg.completion_rate * 100:.1f}%)",
        )
        for xi, yi in zip(x, vals):
            if xi == 0 and idx == 0:
                continue
            ax2.annotate(f"{yi:.1f}%", (xi, yi), textcoords="offset points", xytext=(0, y_offset), ha="center", fontsize=8, color=col)

    ax2.set_xticks(x)
    ax2.set_xticklabels(x_labels, fontsize=9.5)
    ax2.set_ylim(0, 112)
    ax2.set_ylabel("Cohort Retention (%)", fontsize=10, fontweight="bold")
    ax2.set_title("Funnel Retention by Intake Cohort (Feb 'B' vs Oct 'J')", fontsize=11.5, fontweight="bold")
    _apply_clean_style(ax2, "y")
    ax2.legend(loc="upper right", fontsize=9, frameon=True)

    fig.tight_layout(pad=2.0)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)
    return out_path


def plot_demographics_and_withdrawal_timing(
    edu_segments: list[SegmentMetrics],
    staged_df: pd.DataFrame,
    out_path: Path,
) -> Path:
    """Plot completion rate by education level and withdrawal timing over course progress."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5.8), dpi=160)
    fig.patch.set_facecolor("white")

    edu_sorted = sorted(edu_segments, key=lambda s: s.completion_rate)
    labels = [f"{s.segment_value}\n(n={s.cohort_size:,})" for s in edu_sorted]
    rates = [s.completion_rate * 100 for s in edu_sorted]
    err_low = [max(0.0, (s.completion_rate - s.completion_ci_low) * 100) for s in edu_sorted]
    err_high = [max(0.0, (s.completion_ci_high - s.completion_rate) * 100) for s in edu_sorted]
    bar_colors = [PALETTE["amber"] if s.low_sample_warning else PALETTE["sky"] for s in edu_sorted]

    y = np.arange(len(labels))
    bars = ax1.barh(y, rates, xerr=[err_low, err_high], color=bar_colors, capsize=3, alpha=0.9, edgecolor="#0F172A", linewidth=0.5)
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels, fontsize=9)
    max_x = max([r + eh for r, eh in zip(rates, err_high)] or [50]) + 18
    ax1.set_xlim(0, max_x)
    ax1.set_xlabel("Completion Rate (% with 95% Wilson CI)", fontsize=10, fontweight="bold")
    ax1.set_title("Completion by Prior Education (Amber = Low Sample)", fontsize=11.5, fontweight="bold")
    _apply_clean_style(ax1, "x")

    for bar, r, eh, s in zip(bars, rates, err_high, edu_sorted):
        warn = " *" if s.low_sample_warning else ""
        ax1.text(r + eh + 1.8, bar.get_y() + bar.get_height() / 2, f"{r:.1f}%{warn}", va="center", fontsize=8.8, fontweight="bold")

    # Right: In-course withdrawal timing histogram (% of course length)
    unreg = staged_df["unreg_pct"].dropna()
    unreg_in_course = unreg[(unreg >= 0.0) & (unreg <= 1.05)] * 100.0
    if not unreg_in_course.empty:
        ax2.hist(unreg_in_course, bins=20, color=PALETTE["coral"], alpha=0.78, edgecolor="white")
        median_pct = float(unreg_in_course.median())
        ax2.axvline(median_pct, color=PALETTE["navy"], linestyle="--", linewidth=2.0, label=f"Median withdrawal: {median_pct:.1f}% progress")
        ax2.axvline(30.0, color=PALETTE["amber"], linestyle=":", linewidth=1.8, label="Early Momentum cutoff (30%)")
        ax2.legend(loc="upper right", fontsize=9, frameon=True)
    ax2.set_xlabel("Withdrawal Timing (% of Course Length)", fontsize=10, fontweight="bold")
    ax2.set_ylabel("Number of Learners Withdrawing", fontsize=10, fontweight="bold")
    ax2.set_title("When Active Learners Withdraw (Normalized Timeline)", fontsize=11.5, fontweight="bold")
    _apply_clean_style(ax2, "y")

    fig.tight_layout(pad=2.0)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)
    return out_path


def plot_activity_lift_and_assistant(
    activity_lift_df: pd.DataFrame,
    assistant_report: AssistantReport,
    out_path: Path,
) -> Path:
    """Plot VLE activity engagement lift and Rule-Based AI Assistant intervention ranking."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5.8), dpi=160)
    fig.patch.set_facecolor("white")

    # Left: Completers vs Early Dropouts mean clicks by activity type
    df_act = activity_lift_df.head(6).copy()
    if not df_act.empty:
        x = np.arange(len(df_act))
        width = 0.36
        b1 = ax1.bar(
            x - width / 2,
            df_act["completer_mean_clicks"],
            width,
            label="Completers",
            color=PALETTE["emerald"],
            alpha=0.9,
        )
        b2 = ax1.bar(
            x + width / 2,
            df_act["early_dropout_mean_clicks"],
            width,
            label="Early Dropouts",
            color=PALETTE["coral"],
            alpha=0.85,
        )
        ax1.set_xticks(x)
        ax1.set_xticklabels(df_act["activity_type"], fontsize=9.5, fontweight="bold")
        ax1.set_ylabel("Mean VLE Clicks per Learner", fontsize=10, fontweight="bold")
        ax1.set_title("VLE Engagement Separator: Completers vs Early Dropouts", fontsize=11.5, fontweight="bold")
        _apply_clean_style(ax1, "y")
        ax1.legend(loc="upper right", fontsize=9)
        for rect, lift in zip(b1, df_act["click_lift_ratio"]):
            ax1.text(
                rect.get_x() + rect.get_width() / 2,
                rect.get_height() + max(df_act["completer_mean_clicks"].max() * 0.02, 0.5),
                f"{lift:.1f}x",
                ha="center",
                va="bottom",
                fontsize=8.3,
                fontweight="bold",
                color=PALETTE["navy"],
            )

    # Right: Ranked Rule-Based AI Assistant recommendations
    recs = assistant_report.ranked_recommendations[:5][::-1]
    if recs:
        y = np.arange(len(recs))
        titles = [f"#{r.rank} {textwrap.fill(r.title, 34)}" for r in recs]
        scores = [r.score for r in recs]
        rule_tags = [", ".join(t.rule_id for t in r.triggered_rules) for r in recs]
        bars = ax2.barh(y, scores, color=PALETTE["navy"], alpha=0.88)
        ax2.set_yticks(y)
        ax2.set_yticklabels(titles, fontsize=8.4)
        ax2.set_xlim(0, max(scores) * 1.48)
        ax2.set_xlabel("Rule Engine Priority Score", fontsize=10, fontweight="bold")
        ax2.set_title("AI Funnel Assistant: Ranked Interventions & Rule Trace", fontsize=11.5, fontweight="bold")
        _apply_clean_style(ax2, "x")
        for bar, sc, tags in zip(bars, scores, rule_tags):
            ax2.text(
                sc + 0.12,
                bar.get_y() + bar.get_height() / 2,
                f"{sc:.2f} [{tags}]",
                va="center",
                fontsize=8.0,
                color="#0F172A",
            )

    fig.tight_layout(pad=2.0)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)
    return out_path


def generate_full_report(
    df: pd.DataFrame,
    config: FunnelConfig,
    stages: list[FunnelStageResult],
    audit: DataQualityAudit,
    sensitivity_df: pd.DataFrame,
    module_segments: list[SegmentMetrics],
    intake_segments: list[SegmentMetrics],
    edu_segments: list[SegmentMetrics],
    activity_lift_df: pd.DataFrame,
    assistant_report: AssistantReport,
    output_dir: Path | str,
) -> dict[str, Path]:
    """Generate all 4 Matplotlib figures, Markdown report, and JSON summary."""
    out_root = Path(output_dir)
    fig_dir = out_root / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    staged_df = assign_funnel_stages(df, config)

    fig1 = plot_overall_funnel_and_denominators(
        stages, sensitivity_df, fig_dir / "01_overall_funnel_and_denominators.png"
    )
    fig2 = plot_module_and_intake_segmentation(
        module_segments, intake_segments, fig_dir / "02_module_and_intake_segmentation.png"
    )
    fig3 = plot_demographics_and_withdrawal_timing(
        edu_segments, staged_df, fig_dir / "03_learner_demographics_and_dropout_timing.png"
    )
    fig4 = plot_activity_lift_and_assistant(
        activity_lift_df, assistant_report, fig_dir / "04_vle_activity_lift_and_assistant.png"
    )

    # Markdown Funnel Report
    md_lines = [
        "# Course Completion Funnel Analysis Report",
        "",
        "## 1. Methodology & Consistency Decisions",
        f"- **Cohort Scope:** `{config.cohort_scope}`",
        f"- **Window Mode:** `{config.window_mode}`",
        f"- **Monotonic Stage Gating:** `{config.enforce_monotonic_gating}`",
        f"- **Include Banked Assessments:** `{config.include_banked_assessments}`",
        "",
        "## 2. Data Quality & Denominator Audit",
        f"- Total enrollments (`code_module` + `code_presentation` + `id_student`): **{audit.total_enrollments:,}** (across **{audit.unique_students:,}** unique students; **{audit.multi_course_enrollments:,}** repeat/multi-course enrollments)",
        f"- Pre-start unregistrations (`date_unregistration < 0`): **{audit.pre_start_unregistrations:,}**",
        f"- Missing registration dates: **{audit.missing_registration_dates:,}**",
        f"- Status/unregistration mismatches (`Withdrawn` without date / date without `Withdrawn`): **{audit.withdrawn_without_unreg_date:,} / {audit.unreg_date_without_withdrawn:,}**",
        f"- Banked assessment rows (`is_banked == 1`): **{audit.banked_assessment_rows:,}** across **{audit.learners_with_banked_assessments:,}** enrollments",
        f"- Out-of-order completers excluded by monotonic gating: **{audit.out_of_order_milestone_learners:,}**",
        "",
        "## 3. Stage Conversion Funnel",
        "| Stage | Learners | Top-of-Funnel % (95% Wilson CI) | Step-to-Step % | Drop-off Count |",
        "|---|---:|---:|---:|---:|",
    ]
    for st in stages:
        md_lines.append(
            f"| {st.stage_label} | {st.count:,} | "
            f"{st.top_of_funnel_rate * 100:.1f}% ({st.top_ci_low * 100:.1f}%–{st.top_ci_high * 100:.1f}%) | "
            f"{st.step_to_step_rate * 100:.1f}% | {st.drop_off_count:,} |"
        )

    md_lines.extend(
        [
            "",
            "## 4. Denominator & Window Sensitivity Comparison",
            _df_to_markdown(sensitivity_df),
            "",
            "## 5. AI Funnel Assistant Summary & Ranked Interventions",
            "### Key Disengagement Findings",
            *[f"- {bullet}" for bullet in assistant_report.disengagement_summary],
            "",
            "### Top Rule-Based Recommendations",
        ]
    )
    for rec in assistant_report.ranked_recommendations:
        md_lines.append(
            f"{rec.rank}. **{rec.title}** (`{rec.activity_type}`, score `{rec.score:.2f}`) — {rec.rationale}"
        )

    md_lines.extend(["", "### Hypotheses to Test"])
    for hyp in assistant_report.hypotheses:
        md_lines.append(
            f"- **{hyp.hypothesis_id}** [{hyp.target_segment}]: {hyp.intervention} "
            f"(baseline `{hyp.baseline_rate * 100:.1f}%`, target lift `+{hyp.expected_lift_pp:.1f} pp`, "
            f"est. sample `{hyp.required_sample_per_arm:,}`/arm). {hyp.confidence_note}"
        )

    md_lines.extend(["", "### Uncertainty Notes", *[f"- {u}" for u in assistant_report.uncertainty_notes]])

    if assistant_report.api_comparison is not None:
        comp = assistant_report.api_comparison
        md_lines.extend(
            [
                "",
                "### API-Integrated Baseline Comparison",
                f"- **Provider / Model:** `{comp.provider}` / `{comp.model}` (fallback used: `{comp.used_fallback}`)",
                f"- **Numerical Agreement Score:** `{comp.numerical_agreement_score:.2f}`",
                f"- **API Narrative:** {comp.api_summary}",
                f"- **Discrepancies:** {comp.discrepancies or ['None detected']}",
            ]
        )

    md_path = out_root / "funnel_report.md"
    md_path.write_text("\n".join(md_lines), encoding="utf-8")

    summary_payload: dict[str, Any] = {
        "config": {
            "cohort_scope": config.cohort_scope,
            "window_mode": config.window_mode,
            "enforce_monotonic_gating": config.enforce_monotonic_gating,
            "include_banked_assessments": config.include_banked_assessments,
        },
        "audit": audit.to_dict(),
        "stages": [s.to_dict() for s in stages],
        "sensitivity": sensitivity_df.to_dict(orient="records")
        if not sensitivity_df.empty
        else [],
        "vle_activity_lift": activity_lift_df.to_dict(orient="records")
        if not activity_lift_df.empty
        else [],
        "module_segments": [m.to_dict() for m in module_segments],
        "intake_segments": [i.to_dict() for i in intake_segments],
        "education_segments": [e.to_dict() for e in edu_segments],
        "assistant": assistant_report.to_dict(),
    }
    json_path = out_root / "funnel_summary.json"
    json_path.write_text(json.dumps(summary_payload, indent=2), encoding="utf-8")

    return {
        "figure_1": fig1,
        "figure_2": fig2,
        "figure_3": fig3,
        "figure_4": fig4,
        "markdown_report": md_path,
        "json_summary": json_path,
    }
