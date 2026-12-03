"""Course Completion Funnel Analysis package."""

from .ai_assistant import (
    APIFunnelAssistant,
    RuleBasedFunnelAssistant,
    build_approved_project_inputs,
    compare_api_with_baseline,
    run_hybrid_funnel_assistant,
)
from .event_builder import (
    build_learner_funnel_dataset,
    build_standardized_event_log,
    validate_data_dir,
)
from .funnel_engine import (
    assign_funnel_stages,
    compare_denominator_and_window_specs,
    compute_data_quality_audit,
    compute_funnel,
    compute_segmented_funnel,
    compute_vle_activity_lift,
    filter_cohort,
    wilson_confidence_interval,
)
from .models import (
    STAGE_ORDER,
    APIComparisonReport,
    AssistantRecommendation,
    AssistantReport,
    DataQualityAudit,
    FunnelConfig,
    FunnelHypothesis,
    FunnelStageResult,
    RuleTrigger,
    SegmentMetrics,
)
from .reporting import generate_full_report

__all__ = [
    "APIComparisonReport",
    "APIFunnelAssistant",
    "AssistantRecommendation",
    "AssistantReport",
    "DataQualityAudit",
    "FunnelConfig",
    "FunnelHypothesis",
    "FunnelStageResult",
    "RuleBasedFunnelAssistant",
    "RuleTrigger",
    "STAGE_ORDER",
    "SegmentMetrics",
    "assign_funnel_stages",
    "build_approved_project_inputs",
    "build_learner_funnel_dataset",
    "build_standardized_event_log",
    "compare_api_with_baseline",
    "compare_denominator_and_window_specs",
    "compute_data_quality_audit",
    "compute_funnel",
    "compute_segmented_funnel",
    "compute_vle_activity_lift",
    "filter_cohort",
    "generate_full_report",
    "run_hybrid_funnel_assistant",
    "validate_data_dir",
    "wilson_confidence_interval",
]
