# Course Completion Funnel Analysis Report

## 1. Methodology & Consistency Decisions
- **Cohort Scope:** `active_at_start`
- **Window Mode:** `normalized_pct`
- **Monotonic Stage Gating:** `True`
- **Include Banked Assessments:** `False`

## 2. Data Quality & Denominator Audit
- Total enrollments (`code_module` + `code_presentation` + `id_student`): **32,593** (across **28,785** unique students; **3,808** repeat/multi-course enrollments)
- Pre-start unregistrations (`date_unregistration < 0`): **2,678**
- Missing registration dates: **45**
- Status/unregistration mismatches (`Withdrawn` without date / date without `Withdrawn`): **93 / 9**
- Banked assessment rows (`is_banked == 1`): **1,909** across **526** enrollments
- Out-of-order completers excluded by monotonic gating: **455**

## 3. Stage Conversion Funnel
| Stage | Learners | Top-of-Funnel % (95% Wilson CI) | Step-to-Step % | Drop-off Count |
|---|---:|---:|---:|---:|
| 1. Enrolled | 29,915 | 100.0% (100.0%–100.0%) | 100.0% | 0 |
| 2. Activated (Onboarding VLE) | 28,105 | 93.9% (93.7%–94.2%) | 93.9% | 1,810 |
| 3. Early Momentum (VLE + Early Assessment) | 24,625 | 82.3% (81.9%–82.7%) | 87.6% | 3,480 |
| 4. Mid-Course Milestone | 20,168 | 67.4% (66.9%–67.9%) | 81.9% | 4,457 |
| 5. Late-Course Persistence | 18,009 | 60.2% (59.6%–60.8%) | 89.3% | 2,159 |
| 6. Completed (Pass / Distinction) | 14,930 | 49.9% (49.3%–50.5%) | 82.9% | 3,079 |

## 4. Denominator & Window Sensitivity Comparison
| specification | cohort_scope | window_mode | monotonic_gating | denominator_n | enrolled_rate | activated_rate | early_engaged_rate | mid_retained_rate | late_retained_rate | completed_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Baseline (Active at Start + Normalized % + Gated) | active_at_start | normalized_pct | True | 29915 | 100.0 | 93.95 | 82.32 | 67.42 | 60.2 | 49.91 |
| All Registered Denominator (Includes Pre-Start Drops) | all_registered | normalized_pct | True | 32593 | 100.0 | 86.23 | 75.55 | 61.88 | 55.25 | 45.81 |
| Fixed Calendar-Day Windows (Day 14/75/115/180) | active_at_start | calendar_days | True | 29915 | 100.0 | 92.33 | 81.25 | 66.82 | 59.37 | 49.45 |
| Ungated Milestones (Allows Out-of-Order / Banked) | active_at_start | normalized_pct | False | 29915 | 100.0 | 93.95 | 83.17 | 70.48 | 62.46 | 51.43 |

## 5. AI Funnel Assistant Summary & Ranked Interventions
### Key Disengagement Findings
- Overall cohort completion (6. Completed (Pass / Distinction)) is 49.9% (95% Wilson CI: 49.3%-50.5%, n=29,915).
- Steepest relative drop-off occurs at 4. Mid-Course Milestone: 18.1% of learners from the prior stage leave (4,457 learners lost).
- Course-level disparity: Module CCC completes at 41.8% (n=3,971) vs Module AAA at 72.3% (n=728).
- Education gap: 'No Formal quals' learners complete at 32.3% vs 'Post Graduate Qualification' at 66.4% (34.2 pp gap).
- Strongest engagement separator: 'oucontent' shows a 8.8x click ratio between completers (609.9 clicks) and early dropouts (69.3 clicks).

### Top Rule-Based Recommendations
1. **Chunked Interactive Reading Guide (oucontent) + Worked Examples** (`oucontent`, score `9.40`) — [R02] Matches learner preference 'oucontent' (intervention type: oucontent). | [R03] Satisfied tags: vle_activated. | [R04] Prior score 36.0/100 (<50) prioritizes scaffolded remediation. | [R05] Learner has 1 prior attempt(s); boosting early/mid retention support. | [R06] Activity 'oucontent' shows 8.81x higher clicks among completers.
2. **Prerequisite Mastery Primer & Score-Recovery Feedback Clinic** (`resource`, score `8.84`) — [R01] Target stage 'mid_retained' drops 18.1% of prior-stage learners. | [R02] Matches learner preference 'oucontent' (intervention type: resource). | [R03] Satisfied tags: early_assessment_attempted, low_early_score, vle_activated. | [R04] Prior score 36.0/100 (<50) prioritizes scaffolded remediation. | [R05] Learner has 1 prior attempt(s); boosting early/mid retention support. | [R06] Activity 'resource' shows 4.76x higher clicks among completers.
3. **Low-Stakes Diagnostic Quiz Before First Graded TMA** (`quiz`, score `8.60`) — [R02] Matches learner preference 'oucontent' (intervention type: quiz). | [R03] Satisfied tags: vle_activated. | [R04] Prior score 36.0/100 (<50) prioritizes scaffolded remediation. | [R05] Learner has 1 prior attempt(s); boosting early/mid retention support. | [R06] Activity 'quiz' shows 8.28x higher clicks among completers.
4. **Facilitated Study-Group Check-In & TMA Q&A Thread (forumng)** (`forumng`, score `7.20`) — [R01] Target stage 'mid_retained' drops 18.1% of prior-stage learners. | [R02] Matches learner preference 'oucontent' (intervention type: forumng). | [R03] Satisfied tags: early_assessment_attempted, vle_activated. | [R05] Learner has 1 prior attempt(s); boosting early/mid retention support. | [R06] Activity 'forumng' shows 7.59x higher clicks among completers.
5. **Guided Week-0 Course Orientation & First-Click Checklist** (`subpage`, score `5.17`) — [R03] Satisfied tags: enrolled. | [R05] Learner has 1 prior attempt(s); boosting early/mid retention support. | [R06] Activity 'subpage' shows 5.67x higher clicks among completers.

### Hypotheses to Test
- **H1** [All active-at-start learners]: Chunked Interactive Reading Guide (oucontent) + Worked Examples (baseline `81.9%`, target lift `+5.0 pp`, est. sample `826`/arm). 95% Wilson CI on baseline step conversion: 81.4%-82.4%.
- **H2** [code_module=CCC]: Early diagnostic quiz + worked-example oucontent pacing before first TMA (baseline `41.8%`, target lift `+4.5 pp`, est. sample `1,910`/arm). Module CCC baseline 41.8% (n=3,971, CI 40.3%-43.3%).
- **H3** [highest_education=No Formal quals]: Prerequisite primer module + peer forum check-in in Weeks 1-3 (baseline `32.3%`, target lift `+5.0 pp`, est. sample `1,424`/arm). Segment n=316, 95% CI 27.4%-37.6%.

### Uncertainty Notes
- Wide confidence intervals (>10 pp): highest_education=No Formal quals (CI width 10.3 pp), highest_education=Post Graduate Qualification (CI width 10.7 pp)

### API-Integrated Baseline Comparison
- **Provider / Model:** `mock` / `offline-baseline-mock-v1` (fallback used: `False`)
- **Numerical Agreement Score:** `1.00`
- **API Narrative:** Across 29,915 cohort learners, overall completion is 49.9% (95% CI 49.3%-50.5%). The primary disengagement bottleneck is 4. Mid-Course Milestone with a 18.1% step drop-off. Module CCC has the lowest completion at 41.8%.
- **Discrepancies:** ['None detected']