#!/usr/bin/env python3
"""Create compact, reviewable tables from Experiment 004 raw outputs."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any


EXPERIMENT_DIR = Path(__file__).resolve().parent


def attributes_by_type(edge: dict[str, Any]) -> dict[str, list[Any]]:
    values: dict[str, list[Any]] = {}
    for attribute in edge.get("attributes") or []:
        values.setdefault(attribute.get("attribute_type_id", "unknown"), []).append(
            attribute.get("value")
        )
    return values


def flatten(values: list[Any]) -> list[str]:
    flattened: list[str] = []
    for value in values:
        if isinstance(value, list):
            flattened.extend(str(item) for item in value)
        elif value is not None:
            flattened.append(str(value))
    return flattened


def summarize_trapi(path: Path, output_dir: Path) -> dict[str, Any]:
    report = json.loads(path.read_text(encoding="utf-8"))
    query_rows = []
    candidates = []
    for item in report["results"]:
        query = item["query"]
        status = item["request_status"]
        summary = item["summary"]
        query_rows.append(
            {
                "query_id": query["query_id"],
                "root_id": query["root_id"],
                "predicate": query["predicate"],
                "root_position": query.get("root_position", "subject"),
                "status": status["status"],
                "elapsed_seconds": status.get("elapsed_seconds", ""),
                **summary,
            }
        )
        response = item.get("response") or {}
        message = response.get("message") or {}
        graph = message.get("knowledge_graph") or {}
        nodes = graph.get("nodes") or {}
        edges = graph.get("edges") or {}
        auxiliary_graphs = message.get("auxiliary_graphs") or {}
        for result_index, result in enumerate(message.get("results") or []):
            bindings = result.get("node_bindings") or {}
            for binding in bindings.get("candidate") or []:
                candidate_id = binding.get("id", "")
                candidate = nodes.get(candidate_id, {})
                edge_ids = []
                for analysis in result.get("analyses") or []:
                    for bound in (analysis.get("edge_bindings") or {}).values():
                        edge_ids.extend(edge.get("id", "") for edge in bound)
                support_edge_ids: set[str] = set()
                for edge_id in edge_ids:
                    typed = attributes_by_type(edges.get(edge_id, {}))
                    for support_graph_id in flatten(typed.get("biolink:support_graphs", [])):
                        support_edge_ids.update(
                            auxiliary_graphs.get(support_graph_id, {}).get("edges") or []
                        )
                evidence_edge_ids = set(edge_ids) | support_edge_ids
                primary_sources: set[str] = set()
                aggregators: set[str] = set()
                publications: set[str] = set()
                predicates: set[str] = set()
                for edge_id in evidence_edge_ids:
                    edge = edges.get(edge_id, {})
                    predicates.add(edge.get("predicate", ""))
                    for source in edge.get("sources") or []:
                        if source.get("resource_role") == "primary_knowledge_source":
                            primary_sources.add(source.get("resource_id", ""))
                        else:
                            aggregators.add(source.get("resource_id", ""))
                    typed = attributes_by_type(edge)
                    for key, values in typed.items():
                        if "publication" in key or "supporting_documents" in key:
                            publications.update(flatten(values))
                candidates.append(
                    {
                        "query_id": query["query_id"],
                        "result_index": result_index,
                        "candidate_id": candidate_id,
                        "candidate_name": candidate.get("name", ""),
                        "categories": "|".join(candidate.get("categories") or []),
                        "predicates": "|".join(sorted(item for item in predicates if item)),
                        "primary_sources": "|".join(sorted(item for item in primary_sources if item)),
                        "aggregator_sources": "|".join(sorted(item for item in aggregators if item)),
                        "publications": "|".join(sorted(publications)),
                        "publication_count": len(publications),
                        "bound_edge_count": len(set(edge_ids)),
                        "support_edge_count": len(support_edge_ids),
                        "review_classification": "",
                        "review_notes": "",
                    }
                )

    output_dir.mkdir(parents=True, exist_ok=True)
    for filename, rows in (
        ("trapi_query_summary.csv", query_rows),
        ("robokop_candidate_review.csv", candidates),
    ):
        with (output_dir / filename).open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]) if rows else [])
            if rows:
                writer.writeheader()
                writer.writerows(rows)
    return {
        "query_count": len(query_rows),
        "candidate_rows": len(candidates),
        "successful_nonempty_queries": sum(
            row["status"] == "success" and row["result_count"] > 0 for row in query_rows
        ),
        "primary_source_counts": dict(
            Counter(
                source
                for row in candidates
                for source in row["primary_sources"].split("|")
                if source
            )
        ),
        "candidates_with_publications": sum(row["publication_count"] > 0 for row in candidates),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--trapi-input",
        type=Path,
        default=EXPERIMENT_DIR / "output" / "trapi_query_results.json",
    )
    parser.add_argument(
        "--output-dir", type=Path, default=EXPERIMENT_DIR / "output" / "review"
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    summary = summarize_trapi(args.trapi_input, args.output_dir)
    (args.output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    print(f"Wrote review files under {args.output_dir}")


if __name__ == "__main__":
    main()
