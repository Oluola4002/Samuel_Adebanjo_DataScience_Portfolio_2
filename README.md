# 🚀 FlexiSAF Data Science Internship Portfolio
### Exploratory Data Analysis, Statistical Modeling, Visualization & Course Completion Funnel Analytics

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Jupyter](https://img.shields.io/badge/Jupyter-Notebook-F37626?style=flat-square&logo=jupyter&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-Data%20Analysis-150458?style=flat-square&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-Scientific%20Computing-013243?style=flat-square&logo=numpy&logoColor=white)
![Scikit-Learn](https://img.shields.io/badge/Scikit--Learn-Machine%20Learning-F7931E?style=flat-square&logo=scikit-learn&logoColor=white)
![Matplotlib](https://img.shields.io/badge/Matplotlib-Visualization-11557C?style=flat-square)
![Seaborn](https://img.shields.io/badge/Seaborn-Statistical%20Visualization-4C72B0?style=flat-square)
![Pytest](https://img.shields.io/badge/Pytest-11%20Passed-0A9EDC?style=flat-square&logo=pytest&logoColor=white)
![FlexiSAF](https://img.shields.io/badge/FlexiSAF%20Edusoft-Data%20Science%20Internship-DC2626?style=flat-square)
![Capstone](https://img.shields.io/badge/Capstone-Course%20Completion%20Funnel-16A34A?style=flat-square)

**Author:** Samuel Adebanjo  
**Role:** Data Science Intern at FlexiSAF Edusoft  
**Domain:** Applied Statistics, Data Analysis, Machine Learning & Learning Analytics

---

## 📌 Executive Summary

This repository houses the end-to-end coursework and capstone analyses for the **FlexiSAF Data Science Internship Program**.

The projects demonstrate core capabilities across the modern data science workflow:
1. **Module 2 — Exploratory Data Analysis & Statistical Modeling:** Statistical profiling, hypothesis formulation, ANOVA testing, correlation mapping, and regression/classification modeling on the classic Fisher's Iris dataset.
2. **Module 3 — Data Exploration & Visualization:** Visual storytelling and exploratory graphing using **Matplotlib** and **Seaborn**, covering distribution modeling, group comparisons, time trends, and multivariate scatter relationships.
3. **Capstone Project — Course Completion Funnel Analysis & Hybrid AI Funnel Assistant:** End-to-end learner retention funnel engine on the **Open University Learning Analytics Dataset (OULAD)** (`32,593` enrollments, `10.6M+` VLE logs), solving denominator/cohort-window consistency with a Rule-Based + API-Integrated AI Funnel Assistant, CLI prototype, executed notebook, and `pytest` suite.

---

## 📂 Repository Architecture

```text
Data_Science_Portfolio_2/
├── .gitignore                                                                  # Git ignore configuration
├── requirements.txt                                                            # Root portfolio dependencies
├── README.md                                                                   # Master portfolio overview
│
├── Module_02_Exploratory_Data_Analysis/                                        # Module 2 Project Folder
│   ├── README.md                                                               # Detailed Module 2 documentation
│   ├── iris_eda_and_statistical_modeling.ipynb                                 # Interactive Jupyter Notebook
│   └── iris_eda_and_statistical_modeling.py                                    # Executable Python script
│
├── Module_03_Data_Visualization/                                               # Module 3 Project Folder
│   ├── README.md                                                               # Detailed Module 3 documentation
│   ├── data_visualization_mastery.ipynb                                        # Interactive visualization notebook
│   └── data_visualization_techniques.py                                        # Executable Python visualization script
│
├── Capstone_Project_Course_Completion_Funnel_Analysis/                         # Capstone Project Folder
│   ├── README.md                                                               # Detailed methodology & decisions
│   ├── requirements.txt                                                        # Capstone dependencies
│   ├── src/funnel_analysis/                                                    # Core funnel & AI assistant package
│   ├── scripts/                                                                # CLI demo & stratified sampler
│   ├── notebooks/course_completion_funnel_analysis.ipynb                       # Executed end-to-end notebook
│   ├── sample_data/                                                            # Stratified 880-enrollment OULAD sample
│   ├── artifacts/                                                              # Pre-compiled learner funnel tables
│   ├── reports/                                                                # Generated charts, Markdown & JSON reports
│   └── tests/                                                                  # Automated pytest suite (11 tests)
│
├── assets/
│   └── figures/                                                                # Exported Module 3 visualization previews
│       ├── data_vis_fig1.png                                                   # Line & scatter plots
│       └── data_vis_fig2.png                                                   # Histogram & box plots
│
├── Data_Visualization.ipynb                                                    # Original Module 3 submission file
└── Exploratory_Data_Analysis_&_Statistical_Modeling_of_the_Iris_Dataset.ipynb  # Original Module 2 submission file
```

---

## 🔬 Project Breakdown

### 🎯 Capstone Project: Course Completion Funnel Analysis & Hybrid AI Funnel Assistant
> 📄 Full Documentation: [Capstone README](Capstone_Project_Course_Completion_Funnel_Analysis/README.md) · 📓 Notebook: [course_completion_funnel_analysis.ipynb](Capstone_Project_Course_Completion_Funnel_Analysis/notebooks/course_completion_funnel_analysis.ipynb) · 📊 Full Report: [funnel_report.md](Capstone_Project_Course_Completion_Funnel_Analysis/reports/full/funnel_report.md)

* **Dataset:** Open University Learning Analytics Dataset (OULAD — `32,593` enrollments across `28,785` students, `7` modules `AAA`–`GGG`, `22` presentations) + lightweight stratified `sample_data/` (`880` enrollments).
* **Core Challenge Solved (Consistent Denominators & Cohort Windows):**
  * **Unit of Analysis:** Keyed by `learner_course_id` rather than `id_student` so `3,808` multi-course enrollments are preserved.
  * **Denominator Scope:** Separates `2,678` pre-start withdrawals (`active_at_start` `n = 29,915` at `49.91%` completion vs `all_registered` `n = 32,593` at `45.81%`).
  * **Normalized Cohort Windows:** Uses `progress_pct = event_day / module_presentation_length` to align modules with varying lengths (`234–269` days) and first-assessment dates (`Day 12` to `Day 61`).
  * **Monotonic Gating & Banked Scores:** Isolates `1,909` `is_banked == 1` grade transfers and audits `455` out-of-order completers (`49.91%` gated vs `51.43%` ungated).
* **Key Findings:**
  * Steepest drop-off occurs at **Stage 4 (Mid-Course Milestone)** with **18.1%** step attrition (`4,457` learners lost).
  * Module completion ranges from **41.8%** (`CCC`) to **72.3%** (`AAA`); prior-education completion ranges from **32.3%** (`No Formal quals`) to **66.4%** (`Post Graduate Qualification`).
  * Completers generate **8.8x** more `oucontent` clicks (`609.9` vs `69.3`) than early dropouts.
* **Hybrid AI Funnel Assistant:**
  * **Rule-Based Engine:** Ranks interventions using learner preferences, prerequisite tags, prior scores, repeat attempts, and empirical lift with full rule traceability (`R01`–`R06`) plus sample-sized A/B hypotheses.
  * **API-Integrated Comparator:** Supports Gemini, OpenAI-compatible, or offline `mock` mode on aggregate-only inputs (zero PII), validates alignment against the computed baseline, and reports 95% Wilson CI uncertainty.

#### Capstone Visual Preview
![Overall Funnel and Denominator Sensitivity](Capstone_Project_Course_Completion_Funnel_Analysis/reports/full/figures/01_overall_funnel_and_denominators.png)
![VLE Activity Lift and AI Assistant](Capstone_Project_Course_Completion_Funnel_Analysis/reports/full/figures/04_vle_activity_lift_and_assistant.png)

---

### 📊 Module 2: Exploratory Data Analysis & Statistical Modeling

* **Dataset:** Fisher's Iris Dataset (150 samples, 4 continuous features, 3 species: *Setosa*, *Versicolor*, *Virginica*)
* **Core Objectives:**
  * **Summary Metrics:** Computed parametric (mean, variance, standard deviation) and non-parametric (median, mode, IQR) metrics across all features.
  * **Inter-Feature Association:** Generated Pearson correlation coefficients, identifying a significant positive correlation between petal length and petal width ($r = 0.963$).
  * **Hypothesis Testing (ANOVA):** Conducted One-Way Analysis of Variance across species groups, verifying that morphological trait variances are statistically significant ($p < 0.001$).
  * **Supervised Learning Models:**
    * *Linear Regression:* Quantified petal width as a function of petal length ($R^2 > 0.90$).
    * *Logistic Regression:* Implemented a multiclass species classifier to assess separability across morphological dimensions.

### 🎨 Module 3: Data Exploration & Visualization

* **Tooling:** Matplotlib (Pyplot) & Seaborn
* **Core Objectives:**
  * **Time-Series Analysis:** Illustrated dynamic changes and trends over continuous timeframes using styled line plots with gridlines and legends.
  * **Bivariate Correlation:** Mapped multi-feature interactions using color-mapped scatter plots.
  * **Distribution Analysis:** Characterized density and skewness using Kernel Density Estimation (KDE) and histograms.
  * **Group Comparisons:** Highlighted categorical quartiles and outliers via Seaborn box plots.

#### Module 3 Visual Gallery

##### 1. Matplotlib: Line Trend & Correlation Scatter Plot
![Matplotlib Line and Scatter Plots](assets/figures/data_vis_fig1.png)

##### 2. Seaborn: Histogram Distribution & Categorical Box Plot
![Seaborn Histogram and Box Plots](assets/figures/data_vis_fig2.png)

---

## 🛠️ Technology Stack

* **Language:** Python 3.10+
* **Data Manipulation & Profiling:** Pandas, NumPy
* **Scientific & Statistical Computing:** SciPy (Stats), Statsmodels
* **Machine Learning:** Scikit-Learn
* **Data Visualization:** Matplotlib, Seaborn
* **Testing & Interactive Environments:** Pytest, Jupyter Notebook, Google Colaboratory

---

## 🚀 Setup & Execution Guide

### 1. Clone the Repository
```bash
git clone https://github.com/Oluola4002/Samuel_Adebanjo_DataScience_Portfolio_2.git
cd Samuel_Adebanjo_DataScience_Portfolio_2
```

### 2. Create and Activate Virtual Environment
```bash
# On Windows (PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1

# On macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
pip install -r Capstone_Project_Course_Completion_Funnel_Analysis/requirements.txt
```

### 4. Run the Projects, Demo & Tests
```bash
# Run Capstone Funnel Analysis CLI demo (stratified sample / full OULAD)
python Capstone_Project_Course_Completion_Funnel_Analysis/scripts/run_demo.py --dataset sample
python Capstone_Project_Course_Completion_Funnel_Analysis/scripts/run_demo.py --dataset full

# Run Capstone automated test suite
python -m pytest Capstone_Project_Course_Completion_Funnel_Analysis/tests -v

# Run Module 2 & Module 3 scripts
python Module_02_Exploratory_Data_Analysis/iris_eda_and_statistical_modeling.py
python Module_03_Data_Visualization/data_visualization_techniques.py

# Or launch Jupyter
jupyter notebook
```

---

## 👨‍💻 Author & Acknowledgements

* **Author:** [Samuel Adebanjo](https://github.com/Oluola4002)
* **GitHub Profile:** [@Oluola4002](https://github.com/Oluola4002)
* **Email:** [samueloluola.a@gmail.com](mailto:samueloluola.a@gmail.com)
* **Organization:** [FlexiSAF Edusoft Ltd.](https://flexisaf.com/)
* **Internship Program:** FlexiSAF Data Science Internship
