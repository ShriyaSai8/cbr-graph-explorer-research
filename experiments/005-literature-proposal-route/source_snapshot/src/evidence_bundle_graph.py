"""First LangGraph slice: construct a subgroup evidence bundle deterministically.

No LLM is used here.  The graph loads one subgroup, attaches the subgroup's
variable-level metadata, attaches existing semantic mappings to each variable,
and packages the result for later proposal nodes.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CATALOGUE_DIR = PROJECT_ROOT / "catalog"


class EvidenceBundleState(TypedDict, total=False):
    """Data passed from node to node.

    Nodes return only the keys they add or update. LangGraph merges those
    updates into the shared state.
    """

    subgroup_id: str
    catalogue_dir: str
    subgroup: dict[str, Any]
    variables: list[dict[str, Any]]
    semantic_edges: list[dict[str, Any]]
    evidence_bundle: dict[str, Any]


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"Required catalogue file not found: {path}")
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def _json_value(value: str, fallback: Any) -> Any:
    if not value:
        return fallback
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return value


def _integer(value: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def load_subgroup_and_variables(state: EvidenceBundleState) -> dict[str, Any]:
    """Node 1: load the selected subgroup and all of its variable metadata."""

    subgroup_id = state["subgroup_id"]
    catalogue_dir = Path(state.get("catalogue_dir", DEFAULT_CATALOGUE_DIR))

    subgroup = next(
        (
            row
            for row in _read_csv(catalogue_dir / "subgroups.csv")
            if row["subgroup_id"] == subgroup_id
        ),
        None,
    )
    if subgroup is None:
        raise ValueError(f"Unknown subgroup_id: {subgroup_id}")

    variables: list[dict[str, Any]] = []
    for row in _read_csv(catalogue_dir / "cbr_variable_catalogue.csv"):
        if row["subgroup_id"] != subgroup_id:
            continue
        variables.append(
            {
                "variable_id": row["variable_id"],
                "source_local_concept_id": row["source_local_concept_id"],
                "local_code_status": row["local_code_status"],
                "variable_name": row["variable_name"],
                "variable_description": row["variable_description"],
                "data_type": row["data_type"],
                "unit": row["unit"],
                "allowed_values": _json_value(row["allowed_values"], []),
                "local_range": row["local_range"],
                "local_response": row["local_response"],
                "omop_table": row["omop_table"],
                "is_active": row["is_active"].lower() == "true",
                "cohort_availability": _json_value(
                    row["cohort_availability"], []
                ),
            }
        )

    variables.sort(key=lambda item: item["variable_id"])
    return {"catalogue_dir": str(catalogue_dir), "subgroup": subgroup, "variables": variables}


def load_mapped_concepts(state: EvidenceBundleState) -> dict[str, Any]:
    """Node 2: retrieve every primary or qualifier edge for the subgroup."""

    catalogue_dir = Path(state["catalogue_dir"])
    subgroup_id = state["subgroup_id"]
    edges: list[dict[str, Any]] = []

    for row in _read_csv(catalogue_dir / "cbr_semantic_edges.csv"):
        if row["subgroup_id"] != subgroup_id:
            continue
        edges.append(
            {
                "source_local_concept_id": row["source_local_concept_id"],
                "source_variable_name": row["source_variable_name"],
                "edge_role": row["edge_role"],
                "relationship_id": row["relationship_id"],
                "relationship_name": row["relationship_name"],
                "relationship_concept_id": row["relationship_concept_id"],
                "relationship_resolution_status": row[
                    "relationship_resolution_status"
                ],
                "semantic_anchor_concept_id": row["semantic_anchor_concept_id"],
                "target_concept_id": row["target_concept_id"],
                "target_concept_name": row["target_concept_name"],
                "target_vocabulary_id": row["target_vocabulary_id"],
                "target_native_concept_code": row["target_native_concept_code"],
                "target_domain_id": row["target_domain_id"],
                "target_concept_class_id": row["target_concept_class_id"],
                "target_standard_concept": row["target_standard_concept"],
                "target_resolution_status": row["target_resolution_status"],
                "mapping_review_status": row["mapping_review_status"],
            }
        )

    edges.sort(
        key=lambda item: (
            item["source_local_concept_id"],
            item["edge_role"],
            item["target_concept_id"],
        )
    )
    return {"semantic_edges": edges}


def assemble_evidence_bundle(state: EvidenceBundleState) -> dict[str, Any]:
    """Node 3: preserve variable-to-concept provenance in one JSON-ready bundle."""

    subgroup = state["subgroup"]
    variables = state["variables"]
    edges = state["semantic_edges"]

    edges_by_local_concept: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for edge in edges:
        edges_by_local_concept[edge["source_local_concept_id"]].append(edge)

    variable_evidence: list[dict[str, Any]] = []
    variables_with_mappings = 0
    missing_description_count = 0

    for variable in variables:
        mappings = edges_by_local_concept.get(
            variable["source_local_concept_id"], []
        )
        if mappings:
            variables_with_mappings += 1
        if not variable["variable_description"].strip():
            missing_description_count += 1

        variable_evidence.append({**variable, "mapped_concepts": mappings})

    total_variables = len(variables)
    bundle = {
        "schema_version": "0.1.0",
        "bundle_type": "subgroup_domain_membership_evidence",
        "subgroup": {
            "subgroup_id": subgroup["subgroup_id"],
            "instrument_id": subgroup["instrument_id"],
            "instrument_label": subgroup["instrument_label"],
            "subgroup_label": subgroup["subgroup_label"],
            "subgroup_description": subgroup["subgroup_description"],
            "pilot_status": subgroup["pilot_status"],
            "catalogue_counts": {
                "total_variable_count": _integer(subgroup["total_variable_count"]),
                "eligible_variable_count": _integer(
                    subgroup["eligible_variable_count"]
                ),
                "mapped_variable_count": _integer(subgroup["mapped_variable_count"]),
            },
        },
        "observed_counts": {
            "variables_loaded": total_variables,
            "variables_with_mappings": variables_with_mappings,
            "variables_without_mappings": total_variables - variables_with_mappings,
            "semantic_edge_count": len(edges),
            "primary_mapping_count": sum(
                edge["edge_role"] == "PRIMARY_MAPPING" for edge in edges
            ),
            "qualifier_count": sum(
                edge["edge_role"] == "QUALIFIER" for edge in edges
            ),
            "mapping_coverage": (
                round(variables_with_mappings / total_variables, 4)
                if total_variables
                else 0.0
            ),
            "missing_variable_description_count": missing_description_count,
        },
        "variables": variable_evidence,
        "provenance": {
            "subgroup_source": "catalog/subgroups.csv",
            "variable_source": "catalog/cbr_variable_catalogue.csv",
            "mapping_source": "catalog/cbr_semantic_edges.csv",
            "construction_method": "deterministic_langgraph_workflow",
            "llm_used": False,
        },
    }
    return {"evidence_bundle": bundle}


def build_graph():
    """Compile the three-node deterministic LangGraph workflow."""

    graph = StateGraph(EvidenceBundleState)
    graph.add_node("load_subgroup_and_variables", load_subgroup_and_variables)
    graph.add_node("load_mapped_concepts", load_mapped_concepts)
    graph.add_node("assemble_evidence_bundle", assemble_evidence_bundle)

    graph.add_edge(START, "load_subgroup_and_variables")
    graph.add_edge("load_subgroup_and_variables", "load_mapped_concepts")
    graph.add_edge("load_mapped_concepts", "assemble_evidence_bundle")
    graph.add_edge("assemble_evidence_bundle", END)
    return graph.compile()


def run(subgroup_id: str, catalogue_dir: Path = DEFAULT_CATALOGUE_DIR) -> dict[str, Any]:
    """Run the graph and return only its final evidence bundle."""

    result = build_graph().invoke(
        {"subgroup_id": subgroup_id, "catalogue_dir": str(catalogue_dir)}
    )
    return result["evidence_bundle"]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build a deterministic evidence bundle for one CBR subgroup."
    )
    parser.add_argument("subgroup_id", help="Example: subgroup:clinical:3")
    parser.add_argument(
        "--catalogue-dir",
        type=Path,
        default=DEFAULT_CATALOGUE_DIR,
        help="Directory containing normalized CBR catalogue CSV files.",
    )
    parser.add_argument("--output", type=Path, help="Optional JSON output path.")
    args = parser.parse_args()

    bundle = run(args.subgroup_id, args.catalogue_dir)
    rendered = json.dumps(bundle, indent=2, ensure_ascii=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
        print(f"Evidence bundle written to {args.output}")
    else:
        print(rendered)


if __name__ == "__main__":
    main()

