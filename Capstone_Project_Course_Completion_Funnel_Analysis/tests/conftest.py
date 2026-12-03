"""Pytest fixtures for Course Completion Funnel Analysis."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


@pytest.fixture()
def mini_oulad_dir(tmp_path: Path) -> Path:
    """Create a deterministic, edge-case-rich mini OULAD dataset in `tmp_path`."""
    courses = pd.DataFrame(
        [
            {"code_module": "AAA", "code_presentation": "2014B", "module_presentation_length": 200},
            {"code_module": "BBB", "code_presentation": "2014J", "module_presentation_length": 300},
        ]
    )
    assessments = pd.DataFrame(
        [
            {"code_module": "AAA", "code_presentation": "2014B", "id_assessment": 101, "assessment_type": "TMA", "date": 40, "weight": 50},
            {"code_module": "AAA", "code_presentation": "2014B", "id_assessment": 102, "assessment_type": "TMA", "date": 160, "weight": 50},
            {"code_module": "BBB", "code_presentation": "2014J", "id_assessment": 201, "assessment_type": "TMA", "date": 85, "weight": 50},
            {"code_module": "BBB", "code_presentation": "2014J", "id_assessment": 202, "assessment_type": "TMA", "date": 240, "weight": 50},
        ]
    )
    vle = pd.DataFrame(
        [
            {"id_site": 1, "code_module": "AAA", "code_presentation": "2014B", "activity_type": "oucontent", "week_from": "?", "week_to": "?"},
            {"id_site": 2, "code_module": "AAA", "code_presentation": "2014B", "activity_type": "quiz", "week_from": "?", "week_to": "?"},
            {"id_site": 3, "code_module": "BBB", "code_presentation": "2014J", "activity_type": "forumng", "week_from": "?", "week_to": "?"},
        ]
    )

    # 7 enrollments across 6 unique students (student 1 enrolled in both courses)
    info = pd.DataFrame(
        [
            # 1: Full clean completer in AAA (200 days)
            {"code_module": "AAA", "code_presentation": "2014B", "id_student": 1, "gender": "F", "region": "London", "highest_education": "HE Qualification", "imd_band": "50-60%", "age_band": "0-35", "num_of_prev_attempts": 0, "studied_credits": 60, "disability": "N", "final_result": "Pass"},
            # 2: Pre-start withdrawal in AAA (date_unregistration = -5)
            {"code_module": "AAA", "code_presentation": "2014B", "id_student": 2, "gender": "M", "region": "Wales", "highest_education": "A Level or Equivalent", "imd_band": "20-30%", "age_band": "0-35", "num_of_prev_attempts": 0, "studied_credits": 60, "disability": "N", "final_result": "Withdrawn"},
            # 3: Activated, failed early assessment, withdrew at day 90 (45% of 200d)
            {"code_module": "AAA", "code_presentation": "2014B", "id_student": 3, "gender": "F", "region": "Scotland", "highest_education": "Lower Than A Level", "imd_band": "10-20", "age_band": "35-55", "num_of_prev_attempts": 1, "studied_credits": 120, "disability": "Y", "final_result": "Withdrawn"},
            # 4: Out-of-order banked completer in AAA (0 VLE clicks, banked assessment, Pass!)
            {"code_module": "AAA", "code_presentation": "2014B", "id_student": 4, "gender": "M", "region": "North Region", "highest_education": "HE Qualification", "imd_band": "?", "age_band": "35-55", "num_of_prev_attempts": 1, "studied_credits": 60, "disability": "N", "final_result": "Pass"},
            # 5: Multi-course student #1 in BBB (300 days): active at day 82 (27.3% of 300d, > day 75!)
            #    Demonstrates why normalized_pct keeps this learner in Stage 3 while calendar_days drops them!
            {"code_module": "BBB", "code_presentation": "2014J", "id_student": 1, "gender": "F", "region": "London", "highest_education": "HE Qualification", "imd_band": "50-60%", "age_band": "0-35", "num_of_prev_attempts": 0, "studied_credits": 60, "disability": "N", "final_result": "Distinction"},
            # 6: Missing registration date, Withdrawn without unreg date, activated only
            {"code_module": "BBB", "code_presentation": "2014J", "id_student": 5, "gender": "F", "region": "South Region", "highest_education": "Lower Than A Level", "imd_band": "0-10%", "age_band": "0-35", "num_of_prev_attempts": 0, "studied_credits": 180, "disability": "N", "final_result": "Withdrawn"},
            # 7: Retained to end but Fail
            {"code_module": "BBB", "code_presentation": "2014J", "id_student": 6, "gender": "M", "region": "East Anglian Region", "highest_education": "A Level or Equivalent", "imd_band": "70-80%", "age_band": "55<=", "num_of_prev_attempts": 0, "studied_credits": 60, "disability": "N", "final_result": "Fail"},
        ]
    )

    reg = pd.DataFrame(
        [
            {"code_module": "AAA", "code_presentation": "2014B", "id_student": 1, "date_registration": -30, "date_unregistration": "?"},
            {"code_module": "AAA", "code_presentation": "2014B", "id_student": 2, "date_registration": -40, "date_unregistration": -5},
            {"code_module": "AAA", "code_presentation": "2014B", "id_student": 3, "date_registration": -20, "date_unregistration": 80},
            {"code_module": "AAA", "code_presentation": "2014B", "id_student": 4, "date_registration": -10, "date_unregistration": "?"},
            {"code_module": "BBB", "code_presentation": "2014J", "id_student": 1, "date_registration": -25, "date_unregistration": "?"},
            {"code_module": "BBB", "code_presentation": "2014J", "id_student": 5, "date_registration": "?", "date_unregistration": "?"},
            {"code_module": "BBB", "code_presentation": "2014J", "id_student": 6, "date_registration": -15, "date_unregistration": "?"},
        ]
    )

    sa = pd.DataFrame(
        [
            # Student 1 in AAA
            {"id_assessment": 101, "id_student": 1, "date_submitted": 38, "is_banked": 0, "score": 82},
            {"id_assessment": 102, "id_student": 1, "date_submitted": 158, "is_banked": 0, "score": 88},
            # Student 3 in AAA (failed early)
            {"id_assessment": 101, "id_student": 3, "date_submitted": 40, "is_banked": 0, "score": 32},
            # Student 4 in AAA (banked!)
            {"id_assessment": 101, "id_student": 4, "date_submitted": -1, "is_banked": 1, "score": 70},
            # Student 1 in BBB: submitted at day 82 (27.3% <= 30%, but > day 75!)
            {"id_assessment": 201, "id_student": 1, "date_submitted": 82, "is_banked": 0, "score": 91},
            {"id_assessment": 202, "id_student": 1, "date_submitted": 238, "is_banked": 0, "score": 94},
            # Student 6 in BBB: early + mid + late submitted, low scores -> Fail
            {"id_assessment": 201, "id_student": 6, "date_submitted": 60, "is_banked": 0, "score": 35},
            {"id_assessment": 202, "id_student": 6, "date_submitted": 220, "is_banked": 0, "score": 30},
        ]
    )

    vle_rows = [
        # Student 1 in AAA: onboard + 3 early days + mid + late
        ("AAA", "2014B", 1, 1, 2, 10),
        ("AAA", "2014B", 1, 1, 10, 12),
        ("AAA", "2014B", 1, 2, 25, 8),
        ("AAA", "2014B", 1, 1, 100, 15),
        ("AAA", "2014B", 1, 2, 150, 9),
        # Student 3 in AAA: onboard + 3 early days, drops before mid
        ("AAA", "2014B", 3, 1, 3, 5),
        ("AAA", "2014B", 3, 1, 15, 4),
        ("AAA", "2014B", 3, 2, 30, 3),
        # Student 1 in BBB: onboard + 3 early days + mid (day 150) + late (day 225)
        ("BBB", "2014J", 1, 3, 5, 6),
        ("BBB", "2014J", 1, 3, 20, 7),
        ("BBB", "2014J", 1, 3, 45, 5),
        ("BBB", "2014J", 1, 3, 150, 8),
        ("BBB", "2014J", 1, 3, 225, 10),
        # Student 5 in BBB: onboard day 4 only
        ("BBB", "2014J", 5, 3, 4, 2),
        # Student 6 in BBB: onboard + 3 early days + mid + late
        ("BBB", "2014J", 6, 3, 4, 4),
        ("BBB", "2014J", 6, 3, 20, 4),
        ("BBB", "2014J", 6, 3, 40, 4),
        ("BBB", "2014J", 6, 3, 150, 4),
        ("BBB", "2014J", 6, 3, 220, 4),
    ]
    svle = pd.DataFrame(
        vle_rows,
        columns=["code_module", "code_presentation", "id_student", "id_site", "date", "sum_click"],
    )

    courses.to_csv(tmp_path / "courses.csv", index=False)
    assessments.to_csv(tmp_path / "assessments.csv", index=False)
    vle.to_csv(tmp_path / "vle.csv", index=False)
    info.to_csv(tmp_path / "studentInfo.csv", index=False)
    reg.to_csv(tmp_path / "studentRegistration.csv", index=False)
    sa.to_csv(tmp_path / "studentAssessment.csv", index=False)
    svle.to_csv(tmp_path / "studentVle.csv", index=False)
    return tmp_path
