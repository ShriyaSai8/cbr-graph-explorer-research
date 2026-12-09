#!/usr/bin/env python3
"""Pilot domain answers -> Athena candidates -> CBR variable matches."""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

import pandas as pd


QUESTION_IDS = {"CM-MEASURE-01", "CM-BEHAV-01"}

# Deterministic search aliases. These expand retrieval only; they do not assert
# equivalence or select the final ontology concept.
SEARCH_ALIASES = {
    "Healthy dietary pattern": ["healthy dietary pattern", "healthy diet"],
    "Physical activity": ["physical activity"],
    "Nicotine exposure": ["nicotine exposure", "exposure to nicotine"],
    "Sleep health": ["sleep health", "sleep"],
    "Body mass index": ["body mass index"],
    "Blood lipids": ["blood lipids", "blood lipid"],
    "Blood glucose": ["blood glucose", "blood glucose level"],
    "Blood pressure": ["blood pressure"],
    "Harmful alcohol use": ["harmful alcohol use", "alcohol use"],
    "Physical inactivity": ["physical inactivity", "inactive"],
    "Tobacco use": ["tobacco use"],
    "Unhealthy diet": ["unhealthy diet"],
    "Raised blood pressure": ["raised blood pressure", "elevated blood pressure"],
    "Raised blood glucose": ["raised blood glucose", "elevated blood glucose"],
    "Raised blood lipids": ["raised blood lipids", "elevated blood lipids"],
    "Overweight and obesity": ["overweight and obesity", "overweight", "obesity"],
    "Glycaemia": ["glycaemia", "glycemia"],
    "Hypertension": ["hypertension"],
    "Hyperlipidaemia": ["hyperlipidaemia", "hyperlipidemia"],
    "Obesity": ["obesity"],
    "Blood pressure measurement": ["blood pressure measurement", "measurement of blood pressure"],
    "Weight reduction": ["weight reduction", "weight loss"],
    "Dietary salt reduction": ["dietary salt reduction", "salt reduction"],
}


def norm(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()


def load_assertions(path: Path) -> list[dict[str, str]]:
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    return [row for row in rows if row["question_id"] in QUESTION_IDS]


def build_alias_index(assertions: list[dict[str, str]]) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    answer_to_aliases: dict[str, set[str]] = defaultdict(set)
    alias_to_answers: dict[str, set[str]] = defaultdict(set)
    for row in assertions:
        answer = row["answer_concept_label"]
        aliases = SEARCH_ALIASES.get(answer, [answer])
        for alias in aliases:
            normalized = norm(alias)
            answer_to_aliases[answer].add(normalized)
            alias_to_answers[normalized].add(answer)
    return answer_to_aliases, alias_to_answers


def collect_athena_candidates(
    concept_path: Path,
    synonym_path: Path,
    alias_to_answers: dict[str, set[str]],
) -> list[dict[str, str]]:
    candidates: dict[tuple[str, str], dict[str, str]] = {}
    concept_columns = [
        "concept_id",
        "concept_name",
        "domain_id",
        "vocabulary_id",
        "concept_class_id",
        "standard_concept",
        "concept_code",
        "invalid_reason",
    ]
    concept_lookup: dict[str, dict[str, str]] = {}
    for chunk in pd.read_csv(concept_path, sep="\t", dtype=str, chunksize=250_000, keep_default_na=False):
        chunk = chunk[chunk["vocabulary_id"].isin(["SNOMED", "LOINC"])]
        for record in chunk[concept_columns].to_dict("records"):
            concept_lookup[record["concept_id"]] = record
            normalized = norm(record["concept_name"])
            if normalized not in alias_to_answers:
                continue
            for answer in alias_to_answers[normalized]:
                candidates[(answer, record["concept_id"])] = {
                    "answer_concept_label": answer,
                    **record,
                    "match_method": "EXACT_CONCEPT_NAME",
                    "matched_text": record["concept_name"],
                }

    synonym_hits: list[tuple[str, str, str]] = []
    for chunk in pd.read_csv(synonym_path, sep="\t", dtype=str, chunksize=250_000, keep_default_na=False):
        for record in chunk.to_dict("records"):
            normalized = norm(record["concept_synonym_name"])
            if normalized not in alias_to_answers:
                continue
            for answer in alias_to_answers[normalized]:
                synonym_hits.append((answer, record["concept_id"], record["concept_synonym_name"]))
    for answer, concept_id, synonym in synonym_hits:
        record = concept_lookup.get(concept_id)
        if not record:
            continue
        key = (answer, concept_id)
        candidates.setdefault(
            key,
            {
                "answer_concept_label": answer,
                **record,
                "match_method": "EXACT_SYNONYM",
                "matched_text": synonym,
            },
        )
    return sorted(candidates.values(), key=lambda row: (row["answer_concept_label"], row["vocabulary_id"], row["concept_name"]))


def write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str] | None = None) -> None:
    if not rows and not fieldnames:
        raise ValueError(f"Cannot infer columns for empty output {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--assertions", required=True, type=Path)
    parser.add_argument("--concept", required=True, type=Path)
    parser.add_argument("--concept-synonym", required=True, type=Path)
    parser.add_argument("--mapping-catalogue", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()

    assertions = load_assertions(args.assertions)
    answer_to_aliases, alias_to_answers = build_alias_index(assertions)
    candidates = collect_athena_candidates(args.concept, args.concept_synonym, alias_to_answers)

    by_answer: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in candidates:
        by_answer[row["answer_concept_label"]].append(row)

    normalization_summary = []
    for answer in sorted({row["answer_concept_label"] for row in assertions}):
        rows = by_answer.get(answer, [])
        unique_standard_valid = [
            row for row in rows if row["standard_concept"] == "S" and not row["invalid_reason"]
        ]
        if len(unique_standard_valid) == 1:
            status = "UNIQUE_STANDARD_EXACT_CANDIDATE"
            selected = unique_standard_valid[0]["concept_id"]
        elif rows:
            status = "REVIEW_REQUIRED"
            selected = ""
        else:
            status = "NO_EXACT_CANDIDATE"
            selected = ""
        normalization_summary.append(
            {
                "answer_concept_label": answer,
                "search_aliases": " | ".join(sorted(answer_to_aliases[answer])),
                "candidate_count": str(len(rows)),
                "standard_valid_candidate_count": str(len(unique_standard_valid)),
                "normalization_status": status,
                "selected_concept_id": selected,
            }
        )

    mapping_rows = pd.read_excel(args.mapping_catalogue, sheet_name="Semantic Edges", dtype=str).fillna("")
    selected_ids = {
        row["answer_concept_label"]: row["selected_concept_id"]
        for row in normalization_summary
        if row["selected_concept_id"]
    }
    direct_matches: list[dict[str, str]] = []
    for answer, concept_id in selected_ids.items():
        matches = mapping_rows[mapping_rows["mapped_concept_id"] == concept_id]
        for record in matches.to_dict("records"):
            direct_matches.append(
                {
                    "answer_concept_label": answer,
                    "normalized_concept_id": concept_id,
                    "normalized_concept_name": record["mapped_concept_name"],
                    "match_type": "EXACT_MAPPED_CONCEPT_ID",
                    "source_local_concept_id": record["source_local_concept_id"],
                    "source_local_concept_name": record["source_local_concept_name"],
                    "dataset": record["dataset"],
                    "subgroup": record["subgroup"],
                    "mapping_relationship": record["relationship_name"],
                    "mapping_edge_role": record["edge_role"],
                    "mapping_source_file": record["mapping_source_file"],
                }
            )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(args.output_dir / "athena_normalization_candidates.csv", candidates)
    write_csv(args.output_dir / "normalization_summary.csv", normalization_summary)
    direct_fields = [
        "answer_concept_label", "normalized_concept_id", "normalized_concept_name", "match_type",
        "source_local_concept_id", "source_local_concept_name", "dataset", "subgroup",
        "mapping_relationship", "mapping_edge_role", "mapping_source_file",
    ]
    write_csv(args.output_dir / "exact_cbr_matches.csv", direct_matches, direct_fields)
    summary = {
        "experiment": "cardiometabolic_domain_first_pilot",
        "questions": sorted(QUESTION_IDS),
        "evidence_assertions": len(assertions),
        "unique_answer_labels": len(normalization_summary),
        "athena_exact_candidates": len(candidates),
        "unique_standard_exact_normalizations": len(selected_ids),
        "answers_requiring_review": sum(row["normalization_status"] == "REVIEW_REQUIRED" for row in normalization_summary),
        "answers_without_exact_candidate": sum(row["normalization_status"] == "NO_EXACT_CANDIDATE" for row in normalization_summary),
        "exact_cbr_mapping_edges": len(direct_matches),
        "distinct_cbr_local_concepts": len({row["source_local_concept_id"] for row in direct_matches}),
        "scope_note": "Only exact concept-name/synonym normalization and exact mapped-concept-ID retrieval are evaluated in this first pass. No hierarchy expansion or fuzzy matching is included.",
    }
    (args.output_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
