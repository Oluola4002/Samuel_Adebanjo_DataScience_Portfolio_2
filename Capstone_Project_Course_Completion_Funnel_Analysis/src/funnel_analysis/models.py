"""Data models and configuration objects for the Course Completion Funnel Analysis."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

CohortScope = Literal["active_at_start", "all_registered"]
WindowMode = Literal["normalized_pct", "calendar_days"]
DenominatorMode = Literal["top_of_funnel", "step_to_step"]

STAGE_ORDER: tuple[tuple[str, str], ...] = (
    ("enrolled", "1. Enrolled"),
    ("activated", "2. Activated (Onboarding VLE)"),
    ("early_engaged", "3. Early Momentum (VLE + Early Assessment)"),
    ("mid_retained", "4. Mid-Course Milestone"),
    ("late_retained", "5. Late-Course Persistence"),
    ("completed", "6. Completed (Pass / Distinction)"),
)


@dataclass(frozen=True)
class FunnelConfig:
    """Configuration controlling funnel denominators, cohort windows, and gating.

    Attributes:
        cohort_scope: Whether Stage 1 denominator excludes pre-start unregistrations
            (`active_at_start`) or includes every registration row (`all_registered`).
        window_mode: Whether stage time windows scale with `module_presentation_length`
            (`normalized_pct`) or use fixed calendar day cutoffs (`calendar_days`).
        enforce_monotonic_gating: If True, reaching stage k requires having reached
            stage k-1 (ensuring monotonic non-increasing funnel counts).
        include_banked_assessments: Whether `is_banked == 1` assessment transfers count
            toward active engagement stages.
        min_segment_sample: Minimum cohort size below which segments trigger a
            low-sample uncertainty warning.
        activation_max_day: Max calendar day (inclusive) for Stage 2 VLE onboarding.
        activation_max_pct: Max normalized course progress for Stage 2 when
            `window_mode == 'normalized_pct'`.
        early_max_pct: Max normalized progress for Stage 3 early momentum window.
        early_max_day: Max calendar day for Stage 3 when `window_mode == 'calendar_days'`.
        mid_min_pct: Minimum normalized progress reached in Stage 4.
        mid_min_day: Minimum calendar day reached in Stage 4 (`calendar_days` mode).
        late_min_pct: Minimum normalized progress reached in Stage 5.
        late_min_day: Minimum calendar day reached in Stage 5 (`calendar_days` mode).
        min_early_vle_days: Minimum distinct active VLE days required for Stage 3.
    """

    cohort_scope: CohortScope = "active_at_start"
    window_mode: WindowMode = "normalized_pct"
    enforce_monotonic_gating: bool = True
    include_banked_assessments: bool = False
    min_segment_sample: int = 30

    activation_max_day: int = 14
    activation_max_pct: float = 0.08
    early_max_pct: float = 0.30
    early_max_day: int = 75
    mid_min_pct: float = 0.45
    mid_min_day: int = 115
    late_min_pct: float = 0.70
    late_min_day: int = 180
    min_early_vle_days: int = 3


@dataclass
class DataQualityAudit:
    """Explicit audit of OULAD edge cases affecting denominators and windows."""

    total_enrollments: int
    unique_students: int
    multi_course_enrollments: int
    missing_registration_dates: int
    pre_start_unregistrations: int
    withdrawn_without_unreg_date: int
    unreg_date_without_withdrawn: int
    banked_assessment_rows: int
    learners_with_banked_assessments: int
    zero_vle_click_enrollments: int
    out_of_order_milestone_learners: int

    def to_dict(self) -> dict[str, int]:
        return {
            "total_enrollments": self.total_enrollments,
            "unique_students": self.unique_students,
            "multi_course_enrollments": self.multi_course_enrollments,
            "missing_registration_dates": self.missing_registration_dates,
            "pre_start_unregistrations": self.pre_start_unregistrations,
            "withdrawn_without_unreg_date": self.withdrawn_without_unreg_date,
            "unreg_date_without_withdrawn": self.unreg_date_without_withdrawn,
            "banked_assessment_rows": self.banked_assessment_rows,
            "learners_with_banked_assessments": self.learners_with_banked_assessments,
            "zero_vle_click_enrollments": self.zero_vle_click_enrollments,
            "out_of_order_milestone_learners": self.out_of_order_milestone_learners,
        }


@dataclass
class FunnelStageResult:
    """Computed conversion metrics for a single funnel stage."""

    stage_order: int
    stage_key: str
    stage_label: str
    count: int
    cohort_size: int
    top_of_funnel_rate: float
    top_ci_low: float
    top_ci_high: float
    step_to_step_rate: float
    step_ci_low: float
    step_ci_high: float
    drop_off_count: int
    drop_off_pct_of_prev: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "stage_order": self.stage_order,
            "stage_key": self.stage_key,
            "stage_label": self.stage_label,
            "count": self.count,
            "cohort_size": self.cohort_size,
            "top_of_funnel_rate": round(self.top_of_funnel_rate, 4),
            "top_ci_low": round(self.top_ci_low, 4),
            "top_ci_high": round(self.top_ci_high, 4),
            "step_to_step_rate": round(self.step_to_step_rate, 4),
            "step_ci_low": round(self.step_ci_low, 4),
            "step_ci_high": round(self.step_ci_high, 4),
            "drop_off_count": self.drop_off_count,
            "drop_off_pct_of_prev": round(self.drop_off_pct_of_prev, 4),
        }


@dataclass
class SegmentMetrics:
    """Funnel metrics for a single segment slice."""

    segment_dimension: str
    segment_value: str
    cohort_size: int
    low_sample_warning: bool
    stage_counts: dict[str, int]
    stage_top_rates: dict[str, float]
    stage_step_rates: dict[str, float]
    completion_rate: float
    completion_ci_low: float
    completion_ci_high: float
    biggest_drop_transition: str
    biggest_drop_pct: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "segment_dimension": self.segment_dimension,
            "segment_value": self.segment_value,
            "cohort_size": self.cohort_size,
            "low_sample_warning": self.low_sample_warning,
            "stage_counts": self.stage_counts,
            "stage_top_rates": {k: round(v, 4) for k, v in self.stage_top_rates.items()},
            "stage_step_rates": {k: round(v, 4) for k, v in self.stage_step_rates.items()},
            "completion_rate": round(self.completion_rate, 4),
            "completion_ci_low": round(self.completion_ci_low, 4),
            "completion_ci_high": round(self.completion_ci_high, 4),
            "biggest_drop_transition": self.biggest_drop_transition,
            "biggest_drop_pct": round(self.biggest_drop_pct, 4),
        }


@dataclass
class RuleTrigger:
    """Single deterministic rule that contributed to an assistant recommendation."""

    rule_id: str
    rule_name: str
    weight_delta: float
    evidence: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "rule_name": self.rule_name,
            "weight_delta": round(self.weight_delta, 3),
            "evidence": self.evidence,
        }


@dataclass
class AssistantRecommendation:
    """Ranked activity or retention intervention with full rule traceability."""

    rank: int
    activity_id: str
    title: str
    activity_type: str
    target_stage: str
    prerequisite_tags: list[str]
    score: float
    triggered_rules: list[RuleTrigger]
    rationale: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "rank": self.rank,
            "activity_id": self.activity_id,
            "title": self.title,
            "activity_type": self.activity_type,
            "target_stage": self.target_stage,
            "prerequisite_tags": self.prerequisite_tags,
            "score": round(self.score, 3),
            "triggered_rules": [r.to_dict() for r in self.triggered_rules],
            "rationale": self.rationale,
        }


@dataclass
class FunnelHypothesis:
    """Structured A/B experiment hypothesis derived from funnel bottlenecks."""

    hypothesis_id: str
    target_stage: str
    target_segment: str
    intervention: str
    primary_metric: str
    baseline_rate: float
    expected_lift_pp: float
    required_sample_per_arm: int
    confidence_note: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "hypothesis_id": self.hypothesis_id,
            "target_stage": self.target_stage,
            "target_segment": self.target_segment,
            "intervention": self.intervention,
            "primary_metric": self.primary_metric,
            "baseline_rate": round(self.baseline_rate, 4),
            "expected_lift_pp": round(self.expected_lift_pp, 2),
            "required_sample_per_arm": self.required_sample_per_arm,
            "confidence_note": self.confidence_note,
        }


@dataclass
class APIComparisonReport:
    """Comparison of an AI API response against the deterministic computed baseline."""

    provider: str
    model: str
    api_summary: str
    api_hypotheses: list[str]
    baseline_primary_bottleneck: str
    baseline_completion_rate: float
    numerical_agreement_score: float
    discrepancies: list[str]
    uncertainty_flags: list[str]
    used_fallback: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "model": self.model,
            "api_summary": self.api_summary,
            "api_hypotheses": self.api_hypotheses,
            "baseline_primary_bottleneck": self.baseline_primary_bottleneck,
            "baseline_completion_rate": round(self.baseline_completion_rate, 4),
            "numerical_agreement_score": round(self.numerical_agreement_score, 3),
            "discrepancies": self.discrepancies,
            "uncertainty_flags": self.uncertainty_flags,
            "used_fallback": self.used_fallback,
        }


@dataclass
class AssistantReport:
    """Complete output of the Hybrid AI Funnel Assistant."""

    disengagement_summary: list[str]
    ranked_recommendations: list[AssistantRecommendation]
    hypotheses: list[FunnelHypothesis]
    uncertainty_notes: list[str]
    api_comparison: APIComparisonReport | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "disengagement_summary": self.disengagement_summary,
            "ranked_recommendations": [r.to_dict() for r in self.ranked_recommendations],
            "hypotheses": [h.to_dict() for h in self.hypotheses],
            "uncertainty_notes": self.uncertainty_notes,
            "api_comparison": self.api_comparison.to_dict() if self.api_comparison else None,
            "metadata": self.metadata,
        }
