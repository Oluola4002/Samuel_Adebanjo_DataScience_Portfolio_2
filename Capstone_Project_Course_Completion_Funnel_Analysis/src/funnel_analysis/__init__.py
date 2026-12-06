"""Course Completion Funnel Analysis package (PEP 562 lazy exports for lightweight web usage)."""

from __future__ import annotations

from importlib import import_module
from typing import Any

_EXPORTS: dict[str, tuple[str, str]] = {
    "APIComparisonReport": ("models", "APIComparisonReport"),
    "APIFunnelAssistant": ("ai_assistant", "APIFunnelAssistant"),
    "AssistantRecommendation": ("models", "AssistantRecommendation"),
    "AssistantReport": ("models", "AssistantReport"),
    "DataQualityAudit": ("models", "DataQualityAudit"),
    "FunnelConfig": ("models", "FunnelConfig"),
    "FunnelHypothesis": ("models", "FunnelHypothesis"),
    "FunnelStageResult": ("models", "FunnelStageResult"),
    "RuleBasedFunnelAssistant": ("ai_assistant", "RuleBasedFunnelAssistant"),
    "RuleTrigger": ("models", "RuleTrigger"),
    "STAGE_ORDER": ("models", "STAGE_ORDER"),
    "SegmentMetrics": ("models", "SegmentMetrics"),
    "assign_funnel_stages": ("funnel_engine", "assign_funnel_stages"),
    "build_approved_project_inputs": ("ai_assistant", "build_approved_project_inputs"),
    "build_learner_funnel_dataset": ("event_builder", "build_learner_funnel_dataset"),
    "build_standardized_event_log": ("event_builder", "build_standardized_event_log"),
    "compare_api_with_baseline": ("ai_assistant", "compare_api_with_baseline"),
    "compare_denominator_and_window_specs": ("funnel_engine", "compare_denominator_and_window_specs"),
    "compute_data_quality_audit": ("funnel_engine", "compute_data_quality_audit"),
    "compute_funnel": ("funnel_engine", "compute_funnel"),
    "compute_segmented_funnel": ("funnel_engine", "compute_segmented_funnel"),
    "compute_vle_activity_lift": ("funnel_engine", "compute_vle_activity_lift"),
    "filter_cohort": ("funnel_engine", "filter_cohort"),
    "generate_full_report": ("reporting", "generate_full_report"),
    "rank_activities_core": ("rule_engine", "rank_activities_core"),
    "run_hybrid_funnel_assistant": ("ai_assistant", "run_hybrid_funnel_assistant"),
    "validate_data_dir": ("event_builder", "validate_data_dir"),
    "wilson_confidence_interval": ("funnel_engine", "wilson_confidence_interval"),
}

__all__ = sorted(_EXPORTS.keys())


def __getattr__(name: str) -> Any:
    if name not in _EXPORTS:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    submod_name, attr_name = _EXPORTS[name]
    mod = import_module(f".{submod_name}", __name__)
    return getattr(mod, attr_name)
