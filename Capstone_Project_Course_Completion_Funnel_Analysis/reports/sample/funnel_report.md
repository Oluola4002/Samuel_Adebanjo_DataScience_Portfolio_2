# Course Completion Funnel Analysis Report

## 1. Methodology & Consistency Decisions
- **Cohort Scope:** `active_at_start`
- **Window Mode:** `normalized_pct`
- **Monotonic Stage Gating:** `True`
- **Include Banked Assessments:** `False`

## 2. Data Quality & Denominator Audit
- Total enrollments (`code_module` + `code_presentation` + `id_student`): **880** (across **874** unique students; **6** repeat/multi-course enrollments)
- Pre-start unregistrations (`date_unregistration < 0`): **65**
- Missing registration dates: **0**
- Status/unregistration mismatches (`Withdrawn` without date / date without `Withdrawn`): **1 / 0**
- Banked assessment rows (`is_banked == 1`): **84** across **23** enrollments
- Out-of-order completers excluded by monotonic gating: **13**

## 3. Stage Conversion Funnel
| Stage | Learners | Top-of-Funnel % (95% Wilson CI) | Step-to-Step % | Drop-off Count |
|---|---:|---:|---:|---:|
| 1. Enrolled | 815 | 100.0% (99.5%–100.0%) | 100.0% | 0 |
| 2. Activated (Onboarding VLE) | 774 | 95.0% (93.2%–96.3%) | 95.0% | 41 |
| 3. Early Momentum (VLE + Early Assessment) | 670 | 82.2% (79.4%–84.7%) | 86.6% | 104 |
| 4. Mid-Course Milestone | 557 | 68.3% (65.1%–71.4%) | 83.1% | 113 |
| 5. Late-Course Persistence | 500 | 61.3% (58.0%–64.6%) | 89.8% | 57 |
| 6. Completed (Pass / Distinction) | 419 | 51.4% (48.0%–54.8%) | 83.8% | 81 |

## 4. Denominator & Window Sensitivity Comparison
| specification | cohort_scope | window_mode | monotonic_gating | denominator_n | enrolled_rate | activated_rate | early_engaged_rate | mid_retained_rate | late_retained_rate | completed_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Baseline (Active at Start + Normalized % + Gated) | active_at_start | normalized_pct | True | 815 | 100.0 | 94.97 | 82.21 | 68.34 | 61.35 | 51.41 |
| All Registered Denominator (Includes Pre-Start Drops) | all_registered | normalized_pct | True | 880 | 100.0 | 87.95 | 76.14 | 63.3 | 56.82 | 47.61 |
| Fixed Calendar-Day Windows (Day 14/75/115/180) | active_at_start | calendar_days | True | 815 | 100.0 | 93.25 | 81.47 | 68.71 | 60.98 | 51.17 |
| Ungated Milestones (Allows Out-of-Order / Banked) | active_at_start | normalized_pct | False | 815 | 100.0 | 94.97 | 83.07 | 72.64 | 64.42 | 53.01 |

## 5. AI Funnel Assistant Summary & Ranked Interventions
### Key Disengagement Findings
- Overall cohort completion (6. Completed (Pass / Distinction)) is 51.4% (95% Wilson CI: 48.0%-54.8%, n=815).
- Steepest relative drop-off occurs at 4. Mid-Course Milestone: 16.9% of learners from the prior stage leave (113 learners lost).
- Course-level disparity: Module DDD completes at 44.8% (n=145) vs Module AAA at 69.6% (n=79).
- Education gap: 'Lower Than A Level' learners complete at 46.4% vs 'HE Qualification' at 58.1% (11.7 pp gap).
- Strongest engagement separator: 'oucontent' shows a 7.1x click ratio between completers (584.4 clicks) and early dropouts (82.3 clicks).

### Top Rule-Based Recommendations
1. **Chunked Interactive Reading Guide (oucontent) + Worked Examples** (`oucontent`, score `9.40`) — [R02] Matches learner preference 'oucontent' (intervention type: oucontent). | [R03] Satisfied tags: vle_activated. | [R04] Prior score 36.0/100 (<50) prioritizes scaffolded remediation. | [R05] Learner has 1 prior attempt(s); boosting early/mid retention support. | [R06] Activity 'oucontent' shows 7.10x higher clicks among completers.
2. **Prerequisite Mastery Primer & Score-Recovery Feedback Clinic** (`resource`, score `8.87`) — [R01] Target stage 'mid_retained' drops 16.9% of prior-stage learners. | [R02] Matches learner preference 'oucontent' (intervention type: resource). | [R03] Satisfied tags: early_assessment_attempted, low_early_score, vle_activated. | [R04] Prior score 36.0/100 (<50) prioritizes scaffolded remediation. | [R05] Learner has 1 prior attempt(s); boosting early/mid retention support. | [R06] Activity 'resource' shows 5.10x higher clicks among completers.
3. **Low-Stakes Diagnostic Quiz Before First Graded TMA** (`quiz`, score `8.53`) — [R02] Matches learner preference 'oucontent' (intervention type: quiz). | [R03] Satisfied tags: vle_activated. | [R04] Prior score 36.0/100 (<50) prioritizes scaffolded remediation. | [R05] Learner has 1 prior attempt(s); boosting early/mid retention support. | [R06] Activity 'quiz' shows 6.70x higher clicks among completers.
4. **Facilitated Study-Group Check-In & TMA Q&A Thread (forumng)** (`forumng`, score `7.12`) — [R01] Target stage 'mid_retained' drops 16.9% of prior-stage learners. | [R02] Matches learner preference 'oucontent' (intervention type: forumng). | [R03] Satisfied tags: early_assessment_attempted, vle_activated. | [R05] Learner has 1 prior attempt(s); boosting early/mid retention support. | [R06] Activity 'forumng' shows 6.90x higher clicks among completers.
5. **Guided Week-0 Course Orientation & First-Click Checklist** (`subpage`, score `4.97`) — [R03] Satisfied tags: enrolled. | [R05] Learner has 1 prior attempt(s); boosting early/mid retention support. | [R06] Activity 'subpage' shows 4.87x higher clicks among completers.

### Hypotheses to Test
- **H1** [All active-at-start learners]: Chunked Interactive Reading Guide (oucontent) + Worked Examples (baseline `83.1%`, target lift `+5.0 pp`, est. sample `772`/arm). 95% Wilson CI on baseline step conversion: 80.1%-85.8%.
- **H2** [code_module=DDD]: Early diagnostic quiz + worked-example oucontent pacing before first TMA (baseline `44.8%`, target lift `+4.5 pp`, est. sample `1,931`/arm). Module DDD baseline 44.8% (n=145, CI 37.0%-53.0%).
- **H3** [highest_education=Lower Than A Level]: Prerequisite primer module + peer forum check-in in Weeks 1-3 (baseline `46.4%`, target lift `+5.0 pp`, est. sample `1,568`/arm). Segment n=334, 95% CI 41.1%-51.8%.

### Uncertainty Notes
- Low-sample caution (n below threshold, wide Wilson CI): highest_education=No Formal quals (n=7), highest_education=Post Graduate Qualification (n=7)
- Wide confidence intervals (>10 pp): code_module=DDD (CI width 16.0 pp), code_module=FFF (CI width 15.8 pp), code_module=CCC (CI width 22.9 pp), code_module=BBB (CI width 16.5 pp), code_module=EEE (CI width 17.8 pp)

### API-Integrated Baseline Comparison
- **Provider / Model:** `mock` / `offline-baseline-mock-v1` (fallback used: `False`)
- **Numerical Agreement Score:** `1.00`
- **API Narrative:** Across 815 cohort learners, overall completion is 51.4% (95% CI 48.0%-54.8%). The primary disengagement bottleneck is 4. Mid-Course Milestone with a 16.9% step drop-off. Module DDD has the lowest completion at 44.8%.
- **Discrepancies:** ['None detected']