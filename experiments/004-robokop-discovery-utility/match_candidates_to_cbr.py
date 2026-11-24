#!/usr/bin/env python3
"""Lexically screen ROBOKOP candidates against real CBR variable metadata.

This is a candidate-generation aid, not semantic proof. Matches must be reviewed.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
from pathlib import Path


EXPERIMENT_DIR = Path(__file__).resolve().parent
DEFAULT_CODEBOOK = Path(os.environ.get("CBR_CODEBOOK_PATH", "codebook.json"))
ALIASES = {
    "elevated hemoglobin a1c": ["hba1c", "glycated haemoglobin", "glycated hemoglobin"],
    "increased waist to hip ratio": ["waist hip ratio", "waist-to-hip ratio"],
    "abnormal circulating lipid concentration": [
        "cholesterol",
        "triglyceride",
        "high density lipoprotein",
        "low density lipoprotein",
    ],
    "elevated circulating creatinine": ["creatinine"],
    "elevated circulating creatinine concentration": ["serum creatinine"],
    "moderate albuminuria": ["albuminuria", "urine albumin"],
    "overweight": ["body mass index", "bmi"],
}


def normalize(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def terms_for(candidate: str) -> list[str]:
    normalized = normalize(candidate)
    terms = [normalized]
    terms.extend(normalize(alias) for alias in ALIASES.get(normalized, []))
    return [term for term in dict.fromkeys(terms) if len(term) >= 4]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codebook", type=Path, default=DEFAULT_CODEBOOK)
    parser.add_argument(
        "--candidates",
        type=Path,
        default=EXPERIMENT_DIR / "output" / "review" / "robokop_candidate_review.csv",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=EXPERIMENT_DIR / "output" / "review" / "candidate_cbr_lexical_matches.csv",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    variables = json.loads(args.codebook.read_text(encoding="utf-8"))["variables"]
    candidates = list(csv.DictReader(args.candidates.open(encoding="utf-8", newline="")))
    indexed = []
    for variable in variables:
        text = normalize(f"{variable.get('label', '')} {variable.get('description', '')}")
        indexed.append((variable, text))

    rows = []
    for candidate in candidates:
        terms = terms_for(candidate["candidate_name"])
        for variable, text in indexed:
            matched_terms = [term for term in terms if term in text]
            if not matched_terms:
                continue
            rows.append(
                {
                    "candidate_id": candidate["candidate_id"],
                    "candidate_name": candidate["candidate_name"],
                    "matched_term": "|".join(matched_terms),
                    "variable_id": variable.get("variableId", ""),
                    "dataset": variable.get("dataset", ""),
                    "variable_label": variable.get("label", ""),
                    "variable_description": variable.get("description", ""),
                    "review_status": "",
                    "review_notes": "",
                }
            )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]) if rows else [])
        if rows:
            writer.writeheader()
            writer.writerows(rows)
    matched_candidates = {row["candidate_id"] for row in rows}
    print(f"CBR variables: {len(variables)}")
    print(f"ROBOKOP candidates: {len(candidates)}")
    print(f"Candidates with lexical CBR matches: {len(matched_candidates)}")
    print(f"Candidate-variable match rows: {len(rows)}")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
