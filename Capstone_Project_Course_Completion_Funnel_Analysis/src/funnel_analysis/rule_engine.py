"""Pure-Python deterministic rule engine for ranking retention activities & sizing hypotheses."""

from __future__ import annotations

import math
from dataclasses import dataclass

from .models import AssistantRecommendation, RuleTrigger


@dataclass(frozen=True)
class ActivityIntervention:
    """Catalog item representing a course activity or retention intervention."""

    activity_id: str
    title: str
    activity_type: str
    target_stage: str
    prerequisite_tags: tuple[str, ...]
    preferred_for_profiles: tuple[str, ...]
    remediation_for_low_score: bool
    base_priority: float
    expected_lift_pp: float


INTERVENTION_CATALOG: tuple[ActivityIntervention, ...] = (
    ActivityIntervention(
        activity_id="ACT_ONBOARD_TOUR",
        title="Guided Week-0 Course Orientation & First-Click Checklist",
        activity_type="subpage",
        target_stage="activated",
        prerequisite_tags=("enrolled",),
        preferred_for_profiles=("subpage", "homepage", "none", "url"),
        remediation_for_low_score=False,
        base_priority=2.0,
        expected_lift_pp=6.0,
    ),
    ActivityIntervention(
        activity_id="ACT_EARLY_QUIZ_WARMUP",
        title="Low-Stakes Diagnostic Quiz Before First Graded TMA",
        activity_type="quiz",
        target_stage="early_engaged",
        prerequisite_tags=("vle_activated",),
        preferred_for_profiles=("quiz", "oucontent", "resource"),
        remediation_for_low_score=True,
        base_priority=2.2,
        expected_lift_pp=5.5,
    ),
    ActivityIntervention(
        activity_id="ACT_OUCONTENT_SCAFFOLD",
        title="Chunked Interactive Reading Guide (oucontent) + Worked Examples",
        activity_type="oucontent",
        target_stage="early_engaged",
        prerequisite_tags=("vle_activated",),
        preferred_for_profiles=("oucontent", "resource", "subpage"),
        remediation_for_low_score=True,
        base_priority=2.3,
        expected_lift_pp=5.0,
    ),
    ActivityIntervention(
        activity_id="ACT_FORUM_PEER_POD",
        title="Facilitated Study-Group Check-In & TMA Q&A Thread (forumng)",
        activity_type="forumng",
        target_stage="mid_retained",
        prerequisite_tags=("vle_activated", "early_assessment_attempted"),
        preferred_for_profiles=("forumng", "oucontent", "subpage"),
        remediation_for_low_score=False,
        base_priority=1.9,
        expected_lift_pp=4.5,
    ),
    ActivityIntervention(
        activity_id="ACT_REMEDIAL_PREREQ_LAB",
        title="Prerequisite Mastery Primer & Score-Recovery Feedback Clinic",
        activity_type="resource",
        target_stage="mid_retained",
        prerequisite_tags=("vle_activated", "early_assessment_attempted", "low_early_score"),
        preferred_for_profiles=("resource", "oucontent", "quiz"),
        remediation_for_low_score=True,
        base_priority=2.1,
        expected_lift_pp=6.5,
    ),
    ActivityIntervention(
        activity_id="ACT_LATE_CAPSTONE_PACER",
        title="Final-Sprint Exam & Capstone Revision Planner (quiz + oucontent)",
        activity_type="quiz",
        target_stage="late_retained",
        prerequisite_tags=("vle_activated", "early_assessment_attempted", "mid_retained"),
        preferred_for_profiles=("quiz", "oucontent", "resource"),
        remediation_for_low_score=True,
        base_priority=1.8,
        expected_lift_pp=4.0,
    ),
)


def estimate_sample_size_per_arm(
    baseline_rate: float,
    lift_pp: float,
) -> int:
    """Approximate sample size per arm for a two-proportion A/B test (alpha=0.05, power=0.80)."""
    p1 = max(0.01, min(0.98, baseline_rate))
    p2 = max(0.01, min(0.99, p1 + lift_pp / 100.0))
    delta = abs(p2 - p1)
    if delta < 1e-4:
        return 10_000
    z_alpha = 1.95996
    z_beta = 0.84162
    p_bar = (p1 + p2) / 2.0
    num = (
        z_alpha * math.sqrt(2.0 * p_bar * (1.0 - p_bar))
        + z_beta * math.sqrt(p1 * (1.0 - p1) + p2 * (1.0 - p2))
    ) ** 2
    return int(math.ceil(num / (delta ** 2)))


def rank_activities_core(
    stage_drop_map: dict[str, float],
    lift_map: dict[str, float],
    catalog: tuple[ActivityIntervention, ...] = INTERVENTION_CATALOG,
    learner_preference: str = "oucontent",
    satisfied_prereqs: set[str] | None = None,
    previous_score: float | None = None,
    prior_attempts: int = 0,
    top_k: int = 5,
) -> list[AssistantRecommendation]:
    """Score and rank activities with full rule traceability (R01-R06)."""
    prereqs = set(satisfied_prereqs or {"enrolled", "vle_activated"})
    if previous_score is not None:
        prereqs.add("early_assessment_attempted")
        if previous_score < 40.0:
            prereqs.add("low_early_score")

    recommendations: list[AssistantRecommendation] = []
    for item in catalog:
        score = item.base_priority
        triggers: list[RuleTrigger] = []

        # Rule R01: Stage bottleneck severity
        drop_pct = float(stage_drop_map.get(item.target_stage, 0.0))
        if drop_pct >= 0.15:
            delta = round(drop_pct * 5.0, 3)
            score += delta
            triggers.append(
                RuleTrigger(
                    rule_id="R01",
                    rule_name="High Stage Drop-Off Severity",
                    weight_delta=delta,
                    evidence=(
                        f"Target stage '{item.target_stage}' drops "
                        f"{drop_pct * 100:.1f}% of prior-stage learners."
                    ),
                )
            )

        # Rule R02: Learner activity preference match
        if learner_preference in item.preferred_for_profiles:
            delta = 1.6 if learner_preference == item.activity_type else 0.9
            score += delta
            triggers.append(
                RuleTrigger(
                    rule_id="R02",
                    rule_name="Learner Activity Preference Match",
                    weight_delta=delta,
                    evidence=(
                        f"Matches learner preference '{learner_preference}' "
                        f"(intervention type: {item.activity_type})."
                    ),
                )
            )

        # Rule R03: Prerequisite readiness vs blocking penalty
        required = set(item.prerequisite_tags)
        missing = sorted(required - prereqs)
        if not missing:
            delta = 1.2
            score += delta
            triggers.append(
                RuleTrigger(
                    rule_id="R03",
                    rule_name="All Prerequisites Satisfied",
                    weight_delta=delta,
                    evidence=f"Satisfied tags: {', '.join(sorted(required))}.",
                )
            )
        else:
            delta = -1.5 * len(missing)
            score += delta
            triggers.append(
                RuleTrigger(
                    rule_id="R03_PENALTY",
                    rule_name="Missing Prerequisite Tags",
                    weight_delta=delta,
                    evidence=f"Missing prerequisite(s): {', '.join(missing)}.",
                )
            )

        # Rule R04: Previous assessment score remediation / pacing
        if previous_score is not None and previous_score < 50.0 and item.remediation_for_low_score:
            delta = 2.0 if previous_score < 40.0 else 1.1
            score += delta
            triggers.append(
                RuleTrigger(
                    rule_id="R04",
                    rule_name="Low Previous Assessment Remediation",
                    weight_delta=delta,
                    evidence=f"Prior score {previous_score:.1f}/100 (<50) prioritizes scaffolded remediation.",
                )
            )
        elif (
            previous_score is not None
            and previous_score >= 75.0
            and item.activity_id == "ACT_LATE_CAPSTONE_PACER"
        ):
            delta = 1.2
            score += delta
            triggers.append(
                RuleTrigger(
                    rule_id="R04_HIGH",
                    rule_name="High-Performer Persistence Pacing",
                    weight_delta=delta,
                    evidence=f"Strong prior score {previous_score:.1f}/100 supports late-stage completion pacing.",
                )
            )

        # Rule R05: Repeat-attempt risk escalation
        if prior_attempts >= 1 and item.target_stage in {"activated", "early_engaged", "mid_retained"}:
            delta = 0.8
            score += delta
            triggers.append(
                RuleTrigger(
                    rule_id="R05",
                    rule_name="Repeat-Attempt Early Support",
                    weight_delta=delta,
                    evidence=f"Learner has {prior_attempts} prior attempt(s); boosting early/mid retention support.",
                )
            )

        # Rule R06: Empirical VLE activity lift
        act_lift = float(lift_map.get(item.activity_type, 1.0))
        if act_lift >= 2.0:
            delta = min(1.5, round((act_lift - 1.0) * 0.25, 3))
            score += delta
            triggers.append(
                RuleTrigger(
                    rule_id="R06",
                    rule_name="Empirical Completer Engagement Lift",
                    weight_delta=delta,
                    evidence=f"Activity '{item.activity_type}' shows {act_lift:.2f}x higher clicks among completers.",
                )
            )

        rationale = (
            " | ".join(f"[{t.rule_id}] {t.evidence}" for t in triggers)
            or "Baseline catalog priority."
        )
        recommendations.append(
            AssistantRecommendation(
                rank=0,
                activity_id=item.activity_id,
                title=item.title,
                activity_type=item.activity_type,
                target_stage=item.target_stage,
                prerequisite_tags=list(item.prerequisite_tags),
                score=score,
                triggered_rules=triggers,
                rationale=rationale,
            )
        )

    recommendations.sort(key=lambda r: r.score, reverse=True)
    top = recommendations[:top_k]
    for idx, rec in enumerate(top, start=1):
        rec.rank = idx
    return top
