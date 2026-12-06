"""Hybrid AI Funnel Assistant: Rule-Based engine + optional API-Integrated comparator."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from typing import Any, Literal

import pandas as pd

from .models import (
    APIComparisonReport,
    AssistantRecommendation,
    AssistantReport,
    FunnelConfig,
    FunnelHypothesis,
    FunnelStageResult,
    SegmentMetrics,
)
from .rule_engine import (
    INTERVENTION_CATALOG,
    ActivityIntervention,
    estimate_sample_size_per_arm,
    rank_activities_core,
)

APIProvider = Literal["off", "mock", "gemini", "openai"]
_estimate_sample_size_per_arm = estimate_sample_size_per_arm


class RuleBasedFunnelAssistant:
    """Deterministic rule engine ranking disengagement hotspots, activities, and hypotheses."""

    def __init__(self, catalog: tuple[ActivityIntervention, ...] = INTERVENTION_CATALOG):
        self.catalog = catalog

    def summarize_disengagement(
        self,
        stages: list[FunnelStageResult],
        module_segments: list[SegmentMetrics],
        edu_segments: list[SegmentMetrics],
        activity_lift_df: pd.DataFrame,
    ) -> tuple[list[str], list[str]]:
        """Generate factual disengagement bullets and uncertainty notes from computed tables."""
        summary: list[str] = []
        uncertainty_notes: list[str] = []

        if not stages:
            return ["No enrollments matched the selected cohort criteria."], [
                "Empty cohort: unable to estimate confidence intervals."
            ]

        transitions = [st for st in stages if st.stage_order > 1]
        worst_step = max(transitions, key=lambda s: s.drop_off_pct_of_prev)
        largest_volume_drop = max(transitions, key=lambda s: s.drop_off_count)

        final_stage = stages[-1]
        summary.append(
            f"Overall cohort completion ({final_stage.stage_label}) is "
            f"{final_stage.top_of_funnel_rate * 100:.1f}% "
            f"(95% Wilson CI: {final_stage.top_ci_low * 100:.1f}%-{final_stage.top_ci_high * 100:.1f}%, "
            f"n={final_stage.cohort_size:,})."
        )
        summary.append(
            f"Steepest relative drop-off occurs at {worst_step.stage_label}: "
            f"{worst_step.drop_off_pct_of_prev * 100:.1f}% of learners from the prior stage leave "
            f"({worst_step.drop_off_count:,} learners lost)."
        )
        if largest_volume_drop.stage_key != worst_step.stage_key:
            summary.append(
                f"Largest absolute learner loss occurs entering {largest_volume_drop.stage_label} "
                f"({largest_volume_drop.drop_off_count:,} learners)."
            )

        reliable_mods = [s for s in module_segments if not s.low_sample_warning]
        if reliable_mods:
            lowest_mod = reliable_mods[0]
            highest_mod = reliable_mods[-1]
            summary.append(
                f"Course-level disparity: Module {lowest_mod.segment_value} completes at "
                f"{lowest_mod.completion_rate * 100:.1f}% (n={lowest_mod.cohort_size:,}) vs "
                f"Module {highest_mod.segment_value} at {highest_mod.completion_rate * 100:.1f}% "
                f"(n={highest_mod.cohort_size:,})."
            )

        reliable_edu = [s for s in edu_segments if not s.low_sample_warning]
        if len(reliable_edu) >= 2:
            low_edu = reliable_edu[0]
            high_edu = reliable_edu[-1]
            gap_pp = (high_edu.completion_rate - low_edu.completion_rate) * 100
            summary.append(
                f"Education gap: '{low_edu.segment_value}' learners complete at "
                f"{low_edu.completion_rate * 100:.1f}% vs '{high_edu.segment_value}' at "
                f"{high_edu.completion_rate * 100:.1f}% ({gap_pp:.1f} pp gap)."
            )

        if not activity_lift_df.empty:
            top_act = activity_lift_df.iloc[0]
            summary.append(
                f"Strongest engagement separator: '{top_act['activity_type']}' shows a "
                f"{top_act['click_lift_ratio']:.1f}x click ratio between completers "
                f"({top_act['completer_mean_clicks']:.1f} clicks) and early dropouts "
                f"({top_act['early_dropout_mean_clicks']:.1f} clicks)."
            )

        # Uncertainty audit across segments
        low_n_segs = [
            f"{s.segment_dimension}={s.segment_value} (n={s.cohort_size})"
            for s in (*module_segments, *edu_segments)
            if s.low_sample_warning
        ]
        if low_n_segs:
            uncertainty_notes.append(
                "Low-sample caution (n below threshold, wide Wilson CI): "
                + ", ".join(low_n_segs[:5])
            )
        wide_ci_segs = [
            f"{s.segment_dimension}={s.segment_value} "
            f"(CI width {(s.completion_ci_high - s.completion_ci_low) * 100:.1f} pp)"
            for s in (*module_segments, *edu_segments)
            if (s.completion_ci_high - s.completion_ci_low) > 0.10
        ]
        if wide_ci_segs:
            uncertainty_notes.append(
                "Wide confidence intervals (>10 pp): " + ", ".join(wide_ci_segs[:5])
            )
        if not uncertainty_notes:
            uncertainty_notes.append(
                "All primary segments meet minimum sample-size thresholds with 95% Wilson CI widths <=10 pp."
            )

        return summary, uncertainty_notes

    def rank_activities(
        self,
        stages: list[FunnelStageResult],
        activity_lift_df: pd.DataFrame,
        learner_preference: str = "oucontent",
        satisfied_prereqs: set[str] | None = None,
        previous_score: float | None = None,
        prior_attempts: int = 0,
        top_k: int = 5,
    ) -> list[AssistantRecommendation]:
        """Rank activities using preferences, prerequisite tags, previous results, and funnel bottlenecks."""
        stage_drop_map = {st.stage_key: st.drop_off_pct_of_prev for st in stages}
        lift_map: dict[str, float] = {}
        if not activity_lift_df.empty:
            lift_map = dict(
                zip(activity_lift_df["activity_type"], activity_lift_df["click_lift_ratio"])
            )
        return rank_activities_core(
            stage_drop_map=stage_drop_map,
            lift_map=lift_map,
            catalog=self.catalog,
            learner_preference=learner_preference,
            satisfied_prereqs=satisfied_prereqs,
            previous_score=previous_score,
            prior_attempts=prior_attempts,
            top_k=top_k,
        )

    def generate_hypotheses(
        self,
        stages: list[FunnelStageResult],
        module_segments: list[SegmentMetrics],
        edu_segments: list[SegmentMetrics],
        recommendations: list[AssistantRecommendation],
    ) -> list[FunnelHypothesis]:
        """Convert top bottlenecks and ranked rules into testable A/B experiment hypotheses."""
        hypotheses: list[FunnelHypothesis] = []
        transitions = [st for st in stages if st.stage_order > 1]
        if not transitions:
            return hypotheses

        worst_stage = max(transitions, key=lambda s: s.drop_off_pct_of_prev)
        top_rec = recommendations[0] if recommendations else None

        # Hypothesis 1: Biggest overall funnel drop-off
        base_conv = worst_stage.step_to_step_rate
        lift_pp = 5.0
        hypotheses.append(
            FunnelHypothesis(
                hypothesis_id="H1",
                target_stage=worst_stage.stage_label,
                target_segment="All active-at-start learners",
                intervention=(
                    top_rec.title
                    if top_rec
                    else f"Targeted onboarding & nudges prior to {worst_stage.stage_label}"
                ),
                primary_metric=f"Step conversion into {worst_stage.stage_label}",
                baseline_rate=base_conv,
                expected_lift_pp=lift_pp,
                required_sample_per_arm=_estimate_sample_size_per_arm(base_conv, lift_pp),
                confidence_note=(
                    f"95% Wilson CI on baseline step conversion: "
                    f"{worst_stage.step_ci_low * 100:.1f}%-{worst_stage.step_ci_high * 100:.1f}%."
                ),
            )
        )

        # Hypothesis 2: Lowest-completing reliable course module
        reliable_mods = [m for m in module_segments if not m.low_sample_warning]
        if reliable_mods:
            weak_mod = reliable_mods[0]
            hypotheses.append(
                FunnelHypothesis(
                    hypothesis_id="H2",
                    target_stage=weak_mod.biggest_drop_transition,
                    target_segment=f"code_module={weak_mod.segment_value}",
                    intervention="Early diagnostic quiz + worked-example oucontent pacing before first TMA",
                    primary_metric=f"Course completion rate in Module {weak_mod.segment_value}",
                    baseline_rate=weak_mod.completion_rate,
                    expected_lift_pp=4.5,
                    required_sample_per_arm=_estimate_sample_size_per_arm(
                        weak_mod.completion_rate, 4.5
                    ),
                    confidence_note=(
                        f"Module {weak_mod.segment_value} baseline {weak_mod.completion_rate * 100:.1f}% "
                        f"(n={weak_mod.cohort_size:,}, CI {weak_mod.completion_ci_low * 100:.1f}%-"
                        f"{weak_mod.completion_ci_high * 100:.1f}%)."
                    ),
                )
            )

        # Hypothesis 3: Lowest-completing reliable demographic/education segment
        reliable_edu = [e for e in edu_segments if not e.low_sample_warning]
        if reliable_edu:
            weak_edu = reliable_edu[0]
            hypotheses.append(
                FunnelHypothesis(
                    hypothesis_id="H3",
                    target_stage="3. Early Momentum (VLE + Early Assessment)",
                    target_segment=f"highest_education={weak_edu.segment_value}",
                    intervention="Prerequisite primer module + peer forum check-in in Weeks 1-3",
                    primary_metric="Early Momentum reach rate & final course completion",
                    baseline_rate=weak_edu.completion_rate,
                    expected_lift_pp=5.0,
                    required_sample_per_arm=_estimate_sample_size_per_arm(
                        weak_edu.completion_rate, 5.0
                    ),
                    confidence_note=(
                        f"Segment n={weak_edu.cohort_size:,}, 95% CI "
                        f"{weak_edu.completion_ci_low * 100:.1f}%-{weak_edu.completion_ci_high * 100:.1f}%."
                    ),
                )
            )

        return hypotheses


def build_approved_project_inputs(
    stages: list[FunnelStageResult],
    module_segments: list[SegmentMetrics],
    edu_segments: list[SegmentMetrics],
    activity_lift_df: pd.DataFrame,
    config: FunnelConfig,
) -> dict[str, Any]:
    """Construct a sanitized, aggregate-only payload (zero PII) for optional AI API calls."""
    return {
        "methodology": {
            "cohort_scope": config.cohort_scope,
            "window_mode": config.window_mode,
            "enforce_monotonic_gating": config.enforce_monotonic_gating,
        },
        "funnel_stages": [s.to_dict() for s in stages],
        "bottom_modules": [m.to_dict() for m in module_segments[:3]],
        "top_modules": [m.to_dict() for m in module_segments[-2:]],
        "education_segments": [e.to_dict() for e in edu_segments],
        "vle_activity_lift": activity_lift_df.head(6).to_dict(orient="records")
        if not activity_lift_df.empty
        else [],
    }


class APIFunnelAssistant:
    """Optional API-Integrated AI summary & hypothesis generator with baseline validation."""

    def __init__(self, provider: APIProvider = "mock", model: str | None = None):
        self.provider = provider
        self.model = model or self._default_model(provider)

    @staticmethod
    def _default_model(provider: APIProvider) -> str:
        if provider == "gemini":
            return "gemini-2.5-flash"
        if provider == "openai":
            return "gpt-4o-mini"
        if provider == "mock":
            return "offline-baseline-mock-v1"
        return "disabled"

    def _call_gemini(self, prompt: str) -> str:
        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY environment variable is not set.")
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={api_key}"
        )
        body = json.dumps(
            {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            url, data=body, headers={"Content-Type": "application/json"}, method="POST"
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        return payload["candidates"][0]["content"]["parts"][0]["text"]

    def _call_openai(self, prompt: str) -> str:
        api_key = os.environ.get("OPENAI_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY environment variable is not set.")
        base_url = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        url = f"{base_url}/chat/completions"
        body = json.dumps(
            {
                "model": self.model,
                "temperature": 0.2,
                "response_format": {"type": "json_object"},
                "messages": [
                    {
                        "role": "system",
                        "content": "You are a data science funnel analyst. Return JSON with keys 'summary' (string) and 'hypotheses' (list of strings). Cite exact numbers from the provided data and state uncertainty.",
                    },
                    {"role": "user", "content": prompt},
                ],
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        return payload["choices"][0]["message"]["content"]

    def _mock_response(self, approved_inputs: dict[str, Any]) -> dict[str, Any]:
        stages = approved_inputs["funnel_stages"]
        final_stage = stages[-1]
        transitions = [s for s in stages if s["stage_order"] > 1]
        worst = max(transitions, key=lambda s: s["drop_off_pct_of_prev"])
        bottom_mod = approved_inputs["bottom_modules"][0] if approved_inputs["bottom_modules"] else None

        mod_note = (
            f" Module {bottom_mod['segment_value']} has the lowest completion at "
            f"{bottom_mod['completion_rate'] * 100:.1f}%."
            if bottom_mod
            else ""
        )
        summary = (
            f"Across {final_stage['cohort_size']:,} cohort learners, overall completion is "
            f"{final_stage['top_of_funnel_rate'] * 100:.1f}% "
            f"(95% CI {final_stage['top_ci_low'] * 100:.1f}%-{final_stage['top_ci_high'] * 100:.1f}%). "
            f"The primary disengagement bottleneck is {worst['stage_label']} with a "
            f"{worst['drop_off_pct_of_prev'] * 100:.1f}% step drop-off.{mod_note}"
        )
        hypotheses = [
            f"Test an early-engagement diagnostic quiz prior to {worst['stage_label']} to reduce its {worst['drop_off_pct_of_prev'] * 100:.1f}% step drop-off.",
            "Test structured oucontent walkthroughs + peer forum check-ins for Lower Than A Level learners.",
        ]
        return {"summary": summary, "hypotheses": hypotheses}

    def generate_and_compare(
        self,
        approved_inputs: dict[str, Any],
        stages: list[FunnelStageResult],
        uncertainty_notes: list[str],
        allow_fallback: bool = True,
    ) -> APIComparisonReport:
        """Call the configured AI API (or mock), then verify against computed baseline & uncertainty."""
        prompt = (
            "Analyze the following aggregated Course Completion Funnel JSON. "
            "Return JSON with keys 'summary' (concise paragraph citing exact overall completion % "
            "and primary bottleneck stage) and 'hypotheses' (list of 2-3 testable hypotheses).\n\n"
            + json.dumps(approved_inputs, indent=2)
        )

        used_fallback = False
        fallback_reason: str | None = None
        parsed: dict[str, Any]

        if self.provider == "mock":
            parsed = self._mock_response(approved_inputs)
        elif self.provider == "gemini":
            try:
                parsed = json.loads(self._call_gemini(prompt))
            except (urllib.error.URLError, TimeoutError, RuntimeError, json.JSONDecodeError) as exc:
                if not allow_fallback:
                    raise
                used_fallback = True
                fallback_reason = f"Gemini API unavailable ({exc}); used offline baseline comparison."
                parsed = self._mock_response(approved_inputs)
        elif self.provider == "openai":
            try:
                parsed = json.loads(self._call_openai(prompt))
            except (urllib.error.URLError, TimeoutError, RuntimeError, json.JSONDecodeError) as exc:
                if not allow_fallback:
                    raise
                used_fallback = True
                fallback_reason = f"OpenAI API unavailable ({exc}); used offline baseline comparison."
                parsed = self._mock_response(approved_inputs)
        else:
            raise ValueError(f"Unsupported API provider: {self.provider}")

        api_summary = str(parsed.get("summary", ""))
        api_hypotheses = [str(h) for h in parsed.get("hypotheses", [])]

        return compare_api_with_baseline(
            provider=self.provider,
            model=self.model,
            api_summary=api_summary,
            api_hypotheses=api_hypotheses,
            stages=stages,
            uncertainty_notes=uncertainty_notes,
            used_fallback=used_fallback,
            fallback_reason=fallback_reason,
        )


def compare_api_with_baseline(
    provider: str,
    model: str,
    api_summary: str,
    api_hypotheses: list[str],
    stages: list[FunnelStageResult],
    uncertainty_notes: list[str],
    used_fallback: bool = False,
    fallback_reason: str | None = None,
) -> APIComparisonReport:
    """Validate AI-generated text claims against computed funnel baseline metrics."""
    transitions = [s for s in stages if s.stage_order > 1]
    worst_stage = max(transitions, key=lambda s: s.drop_off_pct_of_prev)
    baseline_comp = stages[-1].top_of_funnel_rate

    discrepancies: list[str] = []
    if fallback_reason:
        discrepancies.append(fallback_reason)

    # Check 1: Does API summary mention the true primary bottleneck stage key/label?
    bottleneck_tokens = [
        worst_stage.stage_label.lower(),
        worst_stage.stage_key.replace("_", " ").lower(),
    ]
    summary_lower = api_summary.lower()
    stage_matched = any(tok in summary_lower for tok in bottleneck_tokens)
    if not stage_matched:
        discrepancies.append(
            f"Bottleneck mismatch: computed steepest drop is '{worst_stage.stage_label}', "
            "which was not explicitly identified in the AI summary."
        )

    # Check 2: Compare cited completion percentage against computed completion_rate * 100
    cited_pcts = [float(m) for m in re.findall(r"(\d+(?:\.\d+)?)\s*%", api_summary)]
    comp_pct = baseline_comp * 100.0
    drop_pct = worst_stage.drop_off_pct_of_prev * 100.0

    comp_matched = any(abs(val - comp_pct) <= 1.5 for val in cited_pcts)
    drop_matched = any(abs(val - drop_pct) <= 1.5 for val in cited_pcts)

    if cited_pcts and not comp_matched:
        discrepancies.append(
            f"Completion rate divergence: AI cited {cited_pcts}% vs computed completion {comp_pct:.1f}%."
        )
    if cited_pcts and not drop_matched:
        discrepancies.append(
            f"Drop-off rate divergence: computed step drop at '{worst_stage.stage_label}' is {drop_pct:.1f}%."
        )
    if not cited_pcts:
        discrepancies.append("AI narrative omitted quantitative percentage metrics.")

    checks_passed = sum([stage_matched, comp_matched, drop_matched])
    agreement_score = checks_passed / 3.0

    return APIComparisonReport(
        provider=provider,
        model=model,
        api_summary=api_summary,
        api_hypotheses=api_hypotheses,
        baseline_primary_bottleneck=worst_stage.stage_label,
        baseline_completion_rate=baseline_comp,
        numerical_agreement_score=agreement_score,
        discrepancies=discrepancies,
        uncertainty_flags=list(uncertainty_notes),
        used_fallback=used_fallback,
    )


def run_hybrid_funnel_assistant(
    stages: list[FunnelStageResult],
    module_segments: list[SegmentMetrics],
    edu_segments: list[SegmentMetrics],
    activity_lift_df: pd.DataFrame,
    config: FunnelConfig,
    api_provider: APIProvider = "off",
    api_model: str | None = None,
    learner_preference: str = "oucontent",
    satisfied_prereqs: set[str] | None = None,
    previous_score: float | None = None,
    prior_attempts: int = 0,
) -> AssistantReport:
    """Run the Rule-Based Funnel Assistant and optionally compare with an AI API."""
    rule_engine = RuleBasedFunnelAssistant()
    summary, uncertainty_notes = rule_engine.summarize_disengagement(
        stages, module_segments, edu_segments, activity_lift_df
    )
    recs = rule_engine.rank_activities(
        stages=stages,
        activity_lift_df=activity_lift_df,
        learner_preference=learner_preference,
        satisfied_prereqs=satisfied_prereqs,
        previous_score=previous_score,
        prior_attempts=prior_attempts,
    )
    hypotheses = rule_engine.generate_hypotheses(
        stages=stages,
        module_segments=module_segments,
        edu_segments=edu_segments,
        recommendations=recs,
    )

    api_comparison: APIComparisonReport | None = None
    if api_provider != "off":
        approved_inputs = build_approved_project_inputs(
            stages=stages,
            module_segments=module_segments,
            edu_segments=edu_segments,
            activity_lift_df=activity_lift_df,
            config=config,
        )
        api_client = APIFunnelAssistant(provider=api_provider, model=api_model)
        api_comparison = api_client.generate_and_compare(
            approved_inputs=approved_inputs,
            stages=stages,
            uncertainty_notes=uncertainty_notes,
            allow_fallback=True,
        )

    return AssistantReport(
        disengagement_summary=summary,
        ranked_recommendations=recs,
        hypotheses=hypotheses,
        uncertainty_notes=uncertainty_notes,
        api_comparison=api_comparison,
        metadata={
            "api_provider": api_provider,
            "learner_preference": learner_preference,
            "previous_score": previous_score,
            "prior_attempts": prior_attempts,
        },
    )
