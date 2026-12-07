# 🎯 Course Completion Funnel Analysis & Hybrid AI Funnel Assistant

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Jupyter](https://img.shields.io/badge/Jupyter-Notebook-F37626?style=flat-square&logo=jupyter&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-Data%20Analysis-150458?style=flat-square&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-Scientific%20Computing-013243?style=flat-square&logo=numpy&logoColor=white)
![Matplotlib](https://img.shields.io/badge/Matplotlib-Funnel%20Charts-11557C?style=flat-square)
![Pytest](https://img.shields.io/badge/Pytest-12%20Passed-0A9EDC?style=flat-square&logo=pytest&logoColor=white)
![Dataset](https://img.shields.io/badge/Dataset-OULAD%2032.5k-16A34A?style=flat-square)
![AI%20Assistant](https://img.shields.io/badge/AI%20Funnel%20Assistant-Hybrid%20Rule%20%2B%20API-7C3AED?style=flat-square)

**Capstone Project 8 — Online Course Retention & Funnel Diagnostics**  
**Dataset:** Open University Learning Analytics Dataset (OULAD) + Lightweight Stratified Sample (`sample_data/`)  
**Stack:** Python, Pandas, NumPy, Matplotlib, Jupyter Notebook, Pytest

---

## 1. Problem & Objective

Online learners frequently drop out before completing their courses, but raw clickstream and grade logs rarely provide an apples-to-apples view of *where* and *why* disengagement happens across heterogeneous courses.

This prototype implements an end-to-end funnel analytics system and **Hybrid AI Funnel Assistant**:
1. **Standardized Event Dataset (`event_builder.py`):** Streams and unifies OULAD enrollment, VLE clickstream (`10.6M+` rows via chunked processing), assessment submissions, and unregistration logs into a consistent learner-course timeline.
2. **Stage Conversion Engine (`funnel_engine.py`):** Evaluates a 6-stage monotonic learning funnel with 95% Wilson score confidence intervals and a Data Quality & Denominator Audit.
3. **Multi-Dimensional Segmentation (`funnel_engine.py`):** Slices conversion across modules (`AAA`–`GGG`), intake cohorts (`B` Feb vs `J` Oct), prior education, repeat attempts, and VLE activity types.
4. **Visual & Markdown Funnel Report (`reporting.py`):** Generates 4 multi-panel Matplotlib diagnostic charts alongside Markdown and JSON reports.
5. **Hybrid AI Funnel Assistant (`ai_assistant.py`):**
   - **Rule-Based Engine:** Ranks retention activities using learner preferences, prerequisite tags, previous assessment scores, repeat-attempt history, and funnel bottlenecks—explaining every rule (`R01`–`R06`) that drove each suggestion.
   - **API-Integrated Comparator:** Supports Gemini, OpenAI-compatible, or deterministic `mock` providers using sanitized aggregate-only project inputs (zero PII), then cross-checks the AI narrative against the computed baseline and reports uncertainty.

---

## 2. Analytical & Design Decisions (Main Challenge: Denominators & Cohort Windows)

Defining denominators and cohort windows inconsistently can shift apparent completion and onboarding rates by **4–8 percentage points**. This project enforces and audits four explicit decisions:

| Decision | Problem in Raw OULAD | Choice Implemented & Rationale |
|---|---|---|
| **1. Unit of Analysis** | `32,593` enrollments belong to `28,785` unique `id_student`s (`3,808` multi-course / repeat enrollments). | Key every record by `learner_course_id = code_module + code_presentation + id_student` so multi-course learners are never collapsed. |
| **2. Cohort Denominator (`cohort_scope`)** | `2,678` learners unregistered *before* course start (`date_unregistration < 0`). | Default to `active_at_start` (`n = 29,915`) for learning-funnel diagnostics while retaining `all_registered` (`n = 32,593`) as a selectable sensitivity mode. |
| **3. Cohort Windows (`window_mode`)** | Presentations span `234–269` days (`B` vs `J`) and first non-exam assessments open on Day `12` (`BBB`), Day `33` (`EEE`), and Day `61` (`GGG`). | Default to `normalized_pct` (`event_day / module_presentation_length`) so every module is evaluated over an equivalent proportion of its curriculum, alongside `calendar_days` for comparison. |
| **4. Monotonic Gating & Banked Scores** | `1,909` assessment rows are `is_banked == 1` (transferred from a prior attempt), allowing `455` learners to pass with zero or out-of-order engagement. | Exclude banked scores from active engagement stages and enforce strict cumulative gating (`stage_k <= stage_{k-1}`) by default, while surfacing ungated counts in `DataQualityAudit`. |

### Quantified Sensitivity on Full OULAD (`N = 32,593` Enrollments)

| Specification | Denominator `n` | Activated % | Early Momentum % | Mid-Course % | Late-Course % | Completed % |
|---|---:|---:|---:|---:|---:|---:|
| **Baseline (`active_at_start` + `normalized_pct` + gated)** | **29,915** | **93.95%** | **82.32%** | **67.42%** | **60.20%** | **49.91%** |
| `all_registered` (includes pre-start drops) | 32,593 | 86.23% | 75.55% | 61.88% | 55.25% | 45.81% |
| Fixed `calendar_days` (`14 / 75 / 115 / 180`) | 29,915 | 92.33% | 81.25% | 66.82% | 59.37% | 49.45% |
| Ungated milestones (allows banked / out-of-order) | 29,915 | 93.95% | 83.17% | 70.48% | 62.46% | 51.43% |

---

## 3. Key Funnel Insights (Full OULAD, `n = 29,915` Active-at-Start)

1. **Primary Disengagement Bottleneck:** The steepest step-to-step drop-off and largest absolute learner loss both occur entering **Stage 4: Mid-Course Milestone**, where **18.1%** of Stage 3 learners disengage (`4,457` learners lost; `24,625 -> 20,168`).
2. **Course Module Spread:** Module **CCC** has the lowest completion at **41.8%** (`n = 3,971`), compared to **72.3%** in Module **AAA** (`n = 728`).
3. **Prior Education Gap:** Learners with **No Formal quals** complete at **32.3%** (`n = 316`) vs **66.4%** for **Post Graduate Qualification** (`n = 298`)—a **34.2 percentage-point** gap.
4. **VLE Activity Separator:** Completers generate **8.8x** more clicks on **`oucontent`** (`609.9` vs `69.3` clicks) and **8.3x** more on **`quiz`** (`371.7` vs `44.6`) than early dropouts.

---

## 4. Visual Showcase

### Overall Funnel & Denominator Sensitivity
![Overall Funnel and Denominator Sensitivity](reports/full/figures/01_overall_funnel_and_denominators.png)

### Module & Intake Segmentation
![Module and Intake Segmentation](reports/full/figures/02_module_and_intake_segmentation.png)

### Education Disparities & Withdrawal Timing
![Education and Withdrawal Timing](reports/full/figures/03_learner_demographics_and_dropout_timing.png)

### VLE Activity Lift & AI Assistant Rule Ranking
![VLE Activity Lift and AI Assistant](reports/full/figures/04_vle_activity_lift_and_assistant.png)

---

## 5. Project Structure

```text
Capstone_Project_Course_Completion_Funnel_Analysis/
├── README.md
├── requirements.txt
├── Dataset/                                  # Full OULAD CSVs (including 453 MB studentVle.csv)
├── sample_data/                              # Stratified 880-enrollment OULAD sample (fast demo/tests)
├── artifacts/                                # Cached compiled learner funnel CSVs
├── reports/
│   ├── sample/                               # Charts + funnel_report.md + funnel_summary.json (sample)
│   └── full/                                 # Charts + funnel_report.md + funnel_summary.json (full OULAD)
├── src/funnel_analysis/
│   ├── __init__.py
│   ├── models.py                             # Config, FunnelStageResult, Audit, Assistant dataclasses
│   ├── event_builder.py                      # Chunked OULAD loader & standardized event log builder
│   ├── funnel_engine.py                      # Stage conversion, Wilson CIs, gating, segmentation
│   ├── ai_assistant.py                       # Rule-Based ranking + API baseline comparator
│   └── reporting.py                          # Matplotlib figures, Markdown & JSON report exporter
├── scripts/
│   ├── build_sample_dataset.py               # Reproducible stratified sampler from Dataset/
│   └── run_demo.py                           # End-to-end CLI prototype & demo
├── notebooks/
│   └── course_completion_funnel_analysis.ipynb
└── tests/
    ├── conftest.py
    ├── test_event_builder.py
    ├── test_funnel_engine.py
    ├── test_ai_assistant.py
    └── test_end_to_end.py
```

---

## 6. How to Run the Demo, Notebook & Tests

### Install Dependencies
```bash
pip install -r Capstone_Project_Course_Completion_Funnel_Analysis/requirements.txt
```

### Run the Short CLI Demo (Sample Data — ~1s)
```bash
python Capstone_Project_Course_Completion_Funnel_Analysis/scripts/run_demo.py --dataset sample
```

### Run on Full OULAD (`32,593` Enrollments) & Test Alternative Denominators / AI APIs
> **Note on `studentVle.csv`:** The raw `Dataset/studentVle.csv` (`432.8 MB`) exceeds GitHub's `100 MB` file-size limit and is excluded via `.gitignore`. A pre-compiled full learner-funnel table (`artifacts/learner_funnel_full.csv`) and the full-schema stratified `sample_data/` are included in the repository so `--dataset full` and `--dataset sample` both run immediately after cloning. To rebuild from raw clickstream logs, download OULAD (`studentVle.csv`) from [analyse.kmi.open.ac.uk/open_dataset](https://analyse.kmi.open.ac.uk/open_dataset) into `Dataset/` and pass `--force-rebuild`.

```bash
# Full dataset (first run caches artifacts/learner_funnel_full.csv)
python Capstone_Project_Course_Completion_Funnel_Analysis/scripts/run_demo.py --dataset full

# Compare alternative denominator or calendar-day windows
python Capstone_Project_Course_Completion_Funnel_Analysis/scripts/run_demo.py --dataset sample --cohort all_registered --window calendar_days

# Optional live API mode (compares API narrative against computed baseline)
set GEMINI_API_KEY=your_key_here
python Capstone_Project_Course_Completion_Funnel_Analysis/scripts/run_demo.py --dataset sample --api-mode gemini
```

### Run the Interactive Notebook
```bash
jupyter notebook Capstone_Project_Course_Completion_Funnel_Analysis/notebooks/course_completion_funnel_analysis.ipynb
```

The notebook analyzes all **32,593 OULAD learner-course enrollments**. It rebuilds from the raw `Dataset/` tables when `studentVle.csv` is available; otherwise, it uses the checked-in full-data cache so the analysis can run after cloning without downloading the 453 MB clickstream file. The standardized-event preview in Section 1 intentionally uses the 880-enrollment `sample_data/`; the funnel, segmentation, and report use the full dataset. A rendered copy is available at [course_completion_funnel_analysis.html](notebooks/course_completion_funnel_analysis.html).

### Run Automated Tests
```bash
python -m pytest Capstone_Project_Course_Completion_Funnel_Analysis/tests -v
```
