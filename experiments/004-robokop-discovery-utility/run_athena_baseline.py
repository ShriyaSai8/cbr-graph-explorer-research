#!/usr/bin/env python3
"""Extract bounded direct Athena relationships for the Experiment 004 roots."""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


EXPERIMENT_DIR = Path(__file__).resolve().parent
DEFAULT_VOCABULARY = Path(os.environ.get("ATHENA_VOCABULARY_DIR", "athena-vocabulary"))
ROOTS = {
    "systolic_blood_pressure": "4152194",
    "body_mass_index": "4245997",
    "diabetes_mellitus": "201820",
}
ADMINISTRATIVE_RELATIONSHIPS = {
    "Maps to",
    "Mapped from",
    "Maps to value",
    "Concept replaces",
    "Concept replaced by",
    "Concept same_as to",
    "Concept same_as from",
}

csv.field_size_limit(sys.maxsize)


def read_concepts(path: Path, wanted: set[str]) -> dict[str, dict[str, str]]:
    concepts: dict[str, dict[str, str]] = {}
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            if row["concept_id"] in wanted:
                concepts[row["concept_id"]] = {
                    key: row.get(key, "")
                    for key in (
                        "concept_id",
                        "concept_name",
                        "domain_id",
                        "vocabulary_id",
                        "concept_class_id",
                        "standard_concept",
                        "concept_code",
                        "invalid_reason",
                    )
                }
    return concepts


def extract_relationships(path: Path) -> tuple[list[dict[str, str]], set[str]]:
    root_ids = set(ROOTS.values())
    rows: list[dict[str, str]] = []
    adjacent_ids = set(root_ids)
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            left = row["concept_id_1"]
            right = row["concept_id_2"]
            if left not in root_ids and right not in root_ids:
                continue
            root_id = left if left in root_ids else right
            adjacent_id = right if root_id == left else left
            direction = "outgoing" if root_id == left else "incoming"
            rows.append(
                {
                    "root_id": root_id,
                    "adjacent_id": adjacent_id,
                    "direction": direction,
                    "relationship_id": row["relationship_id"],
                    "valid_start_date": row.get("valid_start_date", ""),
                    "valid_end_date": row.get("valid_end_date", ""),
                    "invalid_reason": row.get("invalid_reason", ""),
                }
            )
            adjacent_ids.add(adjacent_id)
    return rows, adjacent_ids


def build_report(
    relationships: list[dict[str, str]], concepts: dict[str, dict[str, str]]
) -> dict[str, Any]:
    root_names = {concept_id: name for name, concept_id in ROOTS.items()}
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in relationships:
        adjacent = concepts.get(row["adjacent_id"], {})
        enriched = {
            **row,
            "root_key": root_names[row["root_id"]],
            "root_name": concepts.get(row["root_id"], {}).get("concept_name", ""),
            "adjacent_name": adjacent.get("concept_name", ""),
            "adjacent_vocabulary": adjacent.get("vocabulary_id", ""),
            "adjacent_code": adjacent.get("concept_code", ""),
            "adjacent_domain": adjacent.get("domain_id", ""),
            "adjacent_class": adjacent.get("concept_class_id", ""),
            "is_administrative": row["relationship_id"] in ADMINISTRATIVE_RELATIONSHIPS,
            "is_self_edge": row["root_id"] == row["adjacent_id"],
            "is_valid": not row["invalid_reason"] and not adjacent.get("invalid_reason", ""),
        }
        grouped[row["root_id"]].append(enriched)

    roots = []
    for root_key, root_id in ROOTS.items():
        edges = grouped[root_id]
        semantic = [
            edge
            for edge in edges
            if edge["is_valid"] and not edge["is_administrative"] and not edge["is_self_edge"]
        ]
        roots.append(
            {
                "root_key": root_key,
                "root_id": root_id,
                "root_concept": concepts.get(root_id, {}),
                "all_direct_edge_count": len(edges),
                "semantic_direct_edge_count": len(semantic),
                "semantic_unique_adjacent_count": len({edge["adjacent_id"] for edge in semantic}),
                "all_relationship_counts": dict(Counter(edge["relationship_id"] for edge in edges)),
                "semantic_relationship_counts": dict(
                    Counter(edge["relationship_id"] for edge in semantic)
                ),
                "semantic_edges": sorted(
                    semantic,
                    key=lambda edge: (
                        edge["relationship_id"],
                        edge["adjacent_name"],
                        edge["adjacent_id"],
                    ),
                ),
            }
        )
    return {"experiment_id": "004-athena-direct-baseline", "roots": roots}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vocabulary-dir", type=Path, default=DEFAULT_VOCABULARY)
    parser.add_argument(
        "--output",
        type=Path,
        default=EXPERIMENT_DIR / "output" / "athena_direct_baseline.json",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    relationship_path = args.vocabulary_dir / "CONCEPT_RELATIONSHIP.csv"
    concept_path = args.vocabulary_dir / "CONCEPT.csv"
    relationships, wanted_ids = extract_relationships(relationship_path)
    concepts = read_concepts(concept_path, wanted_ids)
    report = build_report(relationships, concepts)
    report["source_files"] = {
        "concept": str(concept_path),
        "concept_relationship": str(relationship_path),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for root in report["roots"]:
        print(
            f"{root['root_key']}: {root['semantic_direct_edge_count']} semantic edges, "
            f"{root['semantic_unique_adjacent_count']} adjacent concepts"
        )
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
