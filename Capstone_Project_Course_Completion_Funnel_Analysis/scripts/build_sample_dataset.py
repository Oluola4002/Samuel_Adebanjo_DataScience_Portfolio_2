"""Create a deterministic stratified OULAD sample dataset for fast demos and testing."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


def build_stratified_sample(
    full_dataset_dir: Path,
    sample_output_dir: Path,
    per_presentation: int = 40,
    random_state: int = 42,
    chunksize: int = 500_000,
) -> dict[str, int]:
    """Sample `per_presentation` enrollments from each `(code_module, code_presentation)`."""
    sample_output_dir.mkdir(parents=True, exist_ok=True)

    courses = pd.read_csv(full_dataset_dir / "courses.csv")
    assessments = pd.read_csv(full_dataset_dir / "assessments.csv")
    vle = pd.read_csv(full_dataset_dir / "vle.csv")
    info = pd.read_csv(full_dataset_dir / "studentInfo.csv")
    reg = pd.read_csv(full_dataset_dir / "studentRegistration.csv")
    sa = pd.read_csv(full_dataset_dir / "studentAssessment.csv")

    sampled_info = (
        info.sample(frac=1.0, random_state=random_state)
        .groupby(["code_module", "code_presentation"], sort=True)
        .head(per_presentation)
        .sort_values(["code_module", "code_presentation", "id_student"])
        .reset_index(drop=True)
    )
    keys = sampled_info[["code_module", "code_presentation", "id_student"]].drop_duplicates()

    sampled_reg = reg.merge(keys, on=["code_module", "code_presentation", "id_student"], how="inner")

    # Assessments belong to a specific presentation via id_assessment
    ass_keys = assessments[["id_assessment", "code_module", "code_presentation"]].merge(
        keys, on=["code_module", "code_presentation"], how="inner"
    )[["id_assessment", "id_student"]].drop_duplicates()
    sampled_sa = sa.merge(ass_keys, on=["id_assessment", "id_student"], how="inner")

    # Filter studentVle.csv in chunks to keep memory minimal
    key_tuples = set(
        zip(keys["code_module"], keys["code_presentation"], keys["id_student"])
    )
    vle_parts: list[pd.DataFrame] = []
    for chunk in pd.read_csv(full_dataset_dir / "studentVle.csv", chunksize=chunksize):
        mask = [
            (m, p, s) in key_tuples
            for m, p, s in zip(chunk["code_module"], chunk["code_presentation"], chunk["id_student"])
        ]
        filtered = chunk.loc[mask]
        if not filtered.empty:
            vle_parts.append(filtered)
    sampled_vle = pd.concat(vle_parts, ignore_index=True) if vle_parts else pd.DataFrame(
        columns=["code_module", "code_presentation", "id_student", "id_site", "date", "sum_click"]
    )

    courses.to_csv(sample_output_dir / "courses.csv", index=False)
    assessments.to_csv(sample_output_dir / "assessments.csv", index=False)
    vle.to_csv(sample_output_dir / "vle.csv", index=False)
    sampled_info.to_csv(sample_output_dir / "studentInfo.csv", index=False)
    sampled_reg.to_csv(sample_output_dir / "studentRegistration.csv", index=False)
    sampled_sa.to_csv(sample_output_dir / "studentAssessment.csv", index=False)
    sampled_vle.to_csv(sample_output_dir / "studentVle.csv", index=False)

    return {
        "enrollments": len(sampled_info),
        "registrations": len(sampled_reg),
        "assessments": len(sampled_sa),
        "vle_rows": len(sampled_vle),
    }


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Build stratified OULAD sample dataset.")
    parser.add_argument("--source", type=Path, default=project_root / "Dataset")
    parser.add_argument("--dest", type=Path, default=project_root / "sample_data")
    parser.add_argument("--per-presentation", type=int, default=40)
    args = parser.parse_args()

    stats = build_stratified_sample(
        full_dataset_dir=args.source,
        sample_output_dir=args.dest,
        per_presentation=args.per_presentation,
    )
    print(f"Sample dataset written to {args.dest}: {stats}")


if __name__ == "__main__":
    main()
