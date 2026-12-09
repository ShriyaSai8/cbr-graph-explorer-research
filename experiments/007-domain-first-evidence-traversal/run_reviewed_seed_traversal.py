#!/usr/bin/env python3
"""Traverse reviewed domain seeds to mapped CBR concepts with bounded ancestry."""

from __future__ import annotations

import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd


def write_graphml(path: Path, nodes: dict[str, dict[str, str]], edges: list[dict[str, str]]) -> None:
    """Write a dependency-free GraphML file with string-valued attributes."""
    namespace = "http://graphml.graphdrawing.org/xmlns"
    ET.register_namespace("", namespace)
    root = ET.Element(f"{{{namespace}}}graphml")
    # GraphML IDs are internal identifiers, not user-facing labels. Sequential
    # IDs avoid whitespace and punctuation problems in strict importers such as
    # Cytoscape; the original stable identifier remains as `canonical_id`.
    safe_ids = {canonical_id: f"n{index}" for index, canonical_id in enumerate(nodes)}
    node_keys = sorted({key for attrs in nodes.values() for key in attrs} | {"canonical_id"})
    edge_keys = sorted({key for edge in edges for key in edge if key not in {"source", "target"}})
    for key in node_keys:
        ET.SubElement(root, f"{{{namespace}}}key", id=f"n_{key}", **{"for": "node", "attr.name": key, "attr.type": "string"})
    for key in edge_keys:
        ET.SubElement(root, f"{{{namespace}}}key", id=f"e_{key}", **{"for": "edge", "attr.name": key, "attr.type": "string"})
    graph = ET.SubElement(root, f"{{{namespace}}}graph", id="cardiometabolic_domain_discovery", edgedefault="directed")
    for canonical_id, attrs in nodes.items():
        node = ET.SubElement(graph, f"{{{namespace}}}node", id=safe_ids[canonical_id])
        for key, value in {"canonical_id": canonical_id, **attrs}.items():
            ET.SubElement(node, f"{{{namespace}}}data", key=f"n_{key}").text = str(value)
    for index, edge_attrs in enumerate(edges):
        edge = ET.SubElement(
            graph, f"{{{namespace}}}edge", id=f"e{index}",
            source=safe_ids[edge_attrs["source"]], target=safe_ids[edge_attrs["target"]],
        )
        for key, value in edge_attrs.items():
            if key not in {"source", "target"}:
                ET.SubElement(edge, f"{{{namespace}}}data", key=f"e_{key}").text = str(value)
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--assertions", required=True, type=Path)
    parser.add_argument("--reviewed-seeds", required=True, type=Path)
    parser.add_argument("--concept", required=True, type=Path)
    parser.add_argument("--concept-ancestor", required=True, type=Path)
    parser.add_argument("--mapping-catalogue", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--max-distance", type=int, default=2)
    args = parser.parse_args()

    assertions = pd.read_csv(args.assertions, dtype=str).fillna("")
    seeds = pd.read_csv(args.reviewed_seeds, dtype=str).fillna("")
    seeds = seeds[seeds["decision_status"].str.startswith("ACCEPTED")].copy()
    mappings = pd.read_excel(args.mapping_catalogue, sheet_name="Semantic Edges", dtype=str).fillna("")
    mapped_ids = set(mappings["mapped_concept_id"])
    seed_ids = set(seeds["seed_concept_id"])

    hits = []
    usecols = ["ancestor_concept_id", "descendant_concept_id", "min_levels_of_separation", "max_levels_of_separation"]
    for chunk in pd.read_csv(
        args.concept_ancestor, sep="\t", dtype=str, usecols=usecols,
        keep_default_na=False, chunksize=1_000_000,
    ):
        distance = pd.to_numeric(chunk["min_levels_of_separation"], errors="coerce")
        hit = chunk[
            chunk["ancestor_concept_id"].isin(seed_ids)
            & chunk["descendant_concept_id"].isin(mapped_ids)
            & (distance <= args.max_distance)
        ].copy()
        if not hit.empty:
            hits.append(hit)
    ancestry = pd.concat(hits, ignore_index=True) if hits else pd.DataFrame(columns=usecols)

    result = (
        seeds.merge(ancestry, left_on="seed_concept_id", right_on="ancestor_concept_id")
        .merge(mappings, left_on="descendant_concept_id", right_on="mapped_concept_id")
        .merge(
            assertions[["answer_concept_label", "question_id", "source_id", "source_locator", "evidence_summary", "assertion_id"]].drop_duplicates(),
            on="answer_concept_label",
            how="left",
        )
    )
    result["ontology_match_type"] = result["min_levels_of_separation"].map(
        lambda value: "EXACT" if str(value) == "0" else f"DESCENDANT_{value}_HOP"
    )
    output_columns = [
        "question_id", "answer_concept_label", "assertion_id", "source_id", "source_locator", "evidence_summary",
        "seed_concept_id", "seed_concept_name", "semantic_role", "decision_status", "decision_rationale",
        "mapped_concept_id", "mapped_concept_name", "min_levels_of_separation", "max_levels_of_separation",
        "ontology_match_type", "source_local_concept_id", "source_local_concept_name", "dataset", "subgroup",
        "relationship_name", "edge_role", "mapping_source_file",
    ]
    result = result[output_columns].drop_duplicates()

    # Reconstruct explicit intermediate concepts for two-hop hierarchy paths.
    two_hop_pairs = result[result["min_levels_of_separation"] == "2"][["seed_concept_id", "mapped_concept_id"]].drop_duplicates()
    resolved_paths = pd.DataFrame(columns=["seed_concept_id", "mapped_concept_id", "intermediate_concept_id"])
    if not two_hop_pairs.empty:
        first_hops, second_hops = [], []
        seed_pair_ids = set(two_hop_pairs["seed_concept_id"])
        mapped_pair_ids = set(two_hop_pairs["mapped_concept_id"])
        for chunk in pd.read_csv(
            args.concept_ancestor, sep="\t", dtype=str,
            usecols=["ancestor_concept_id", "descendant_concept_id", "min_levels_of_separation"],
            keep_default_na=False, chunksize=1_000_000,
        ):
            first = chunk[(chunk["ancestor_concept_id"].isin(seed_pair_ids)) & (chunk["min_levels_of_separation"] == "1")]
            second = chunk[(chunk["descendant_concept_id"].isin(mapped_pair_ids)) & (chunk["min_levels_of_separation"] == "1")]
            if not first.empty:
                first_hops.append(first)
            if not second.empty:
                second_hops.append(second)
        first = pd.concat(first_hops)[["ancestor_concept_id", "descendant_concept_id"]].rename(
            columns={"ancestor_concept_id": "seed_concept_id", "descendant_concept_id": "intermediate_concept_id"}
        )
        second = pd.concat(second_hops)[["ancestor_concept_id", "descendant_concept_id"]].rename(
            columns={"ancestor_concept_id": "intermediate_concept_id", "descendant_concept_id": "mapped_concept_id"}
        )
        resolved_paths = two_hop_pairs.merge(first, on="seed_concept_id").merge(
            second, on=["intermediate_concept_id", "mapped_concept_id"]
        ).drop_duplicates()
        path_ids = set(resolved_paths[["seed_concept_id", "intermediate_concept_id", "mapped_concept_id"]].stack())
        concept_records = []
        for chunk in pd.read_csv(
            args.concept, sep="\t", dtype=str,
            usecols=["concept_id", "concept_name", "concept_code"], keep_default_na=False, chunksize=250_000,
        ):
            selected = chunk[chunk["concept_id"].isin(path_ids)]
            if not selected.empty:
                concept_records.append(selected)
        concept_lookup = pd.concat(concept_records).set_index("concept_id")
        for concept_column, prefix in [
            ("seed_concept_id", "seed"), ("intermediate_concept_id", "intermediate"), ("mapped_concept_id", "mapped")
        ]:
            resolved_paths[f"{prefix}_concept_name"] = resolved_paths[concept_column].map(concept_lookup["concept_name"])
            resolved_paths[f"{prefix}_concept_code"] = resolved_paths[concept_column].map(concept_lookup["concept_code"])

    args.output_dir.mkdir(parents=True, exist_ok=True)
    result.to_csv(args.output_dir / "domain_to_cbr_evidence_chains.csv", index=False)
    seeds.to_csv(args.output_dir / "reviewed_seed_decisions.csv", index=False)
    resolved_paths.to_csv(args.output_dir / "resolved_two_hop_paths.csv", index=False)

    # A compact graph preserves node types and edge provenance for Cytoscape.
    nodes: dict[str, dict[str, str]] = {}
    edges: list[dict[str, str]] = []
    domain_id = "domain:cardiometabolic_health"
    nodes[domain_id] = {"label": "Cardiometabolic health", "node_type": "DOMAIN"}
    intermediate_lookup: dict[tuple[str, str], list[dict[str, str]]] = {}
    for path_row in resolved_paths.to_dict("records"):
        intermediate_lookup.setdefault((path_row["seed_concept_id"], path_row["mapped_concept_id"]), []).append(path_row)
    for row in result.to_dict("records"):
        answer_id = f"answer:{row['answer_concept_label']}"
        seed_id = f"athena:{row['seed_concept_id']}"
        mapped_id = f"athena:{row['mapped_concept_id']}"
        variable_id = f"cbr:{row['source_local_concept_id']}"
        nodes[answer_id] = {"label": row["answer_concept_label"], "node_type": "EVIDENCE_ANSWER"}
        nodes[seed_id] = {"label": row["seed_concept_name"], "node_type": "REVIEWED_SEED", "concept_id": row["seed_concept_id"], "semantic_role": row["semantic_role"]}
        nodes[mapped_id] = {"label": row["mapped_concept_name"], "node_type": "MAPPED_CONCEPT", "concept_id": row["mapped_concept_id"]}
        nodes[variable_id] = {"label": row["source_local_concept_name"], "node_type": "CBR_VARIABLE", "dataset": row["dataset"], "subgroup": row["subgroup"]}
        edges.extend([
            {"source": domain_id, "target": answer_id, "relationship": "SUPPORTED_BY_ANSWER", "source_id": row["source_id"], "source_locator": row["source_locator"]},
            {"source": answer_id, "target": seed_id, "relationship": "NORMALIZED_TO", "decision_status": row["decision_status"]},
            {"source": mapped_id, "target": variable_id, "relationship": "CBR_MAPPING", "mapping_relationship": row["relationship_name"], "mapping_source_file": row["mapping_source_file"]},
        ])
        if row["min_levels_of_separation"] == "2":
            for path_row in intermediate_lookup.get((row["seed_concept_id"], row["mapped_concept_id"]), []):
                intermediate_id = f"athena:{path_row['intermediate_concept_id']}"
                nodes[intermediate_id] = {
                    "label": path_row["intermediate_concept_name"], "node_type": "INTERMEDIATE_CONCEPT",
                    "concept_id": path_row["intermediate_concept_id"],
                }
                edges.extend([
                    {"source": seed_id, "target": intermediate_id, "relationship": "IS_ANCESTOR_OF", "distance": "1"},
                    {"source": intermediate_id, "target": mapped_id, "relationship": "IS_ANCESTOR_OF", "distance": "1"},
                ])
        else:
            edges.append({"source": seed_id, "target": mapped_id, "relationship": row["ontology_match_type"], "distance": row["min_levels_of_separation"]})
    # Cytoscape imports these as edge-table columns. `label` is deliberately
    # explicit so it can be selected under Style -> Edge -> Label; `interaction`
    # and `name` provide familiar Cytoscape defaults for inspection/search.
    for edge in edges:
        edge["label"] = edge["relationship"]
        edge["interaction"] = edge["relationship"]
        edge["name"] = f"{edge['source']} ({edge['relationship']}) {edge['target']}"

    # Deduplicate repeated provenance edges created by multiple assertion rows.
    unique_edges = list({tuple(sorted(edge.items())): edge for edge in edges}.values())
    write_graphml(args.output_dir / "domain_to_cbr_evidence_graph.graphml", nodes, unique_edges)
    pd.DataFrame([{"node_id": key, **value} for key, value in nodes.items()]).fillna("").to_csv(args.output_dir / "visualization_nodes.csv", index=False)
    pd.DataFrame(unique_edges).fillna("").to_csv(args.output_dir / "visualization_edges.csv", index=False)

    per_seed = (
        result.groupby(["answer_concept_label", "seed_concept_id", "seed_concept_name", "min_levels_of_separation"], dropna=False)
        .agg(distinct_cbr_variables=("source_local_concept_id", "nunique"), distinct_mapped_concepts=("mapped_concept_id", "nunique"))
        .reset_index()
    )
    per_seed.to_csv(args.output_dir / "coverage_by_seed_and_distance.csv", index=False)
    summary = {
        "accepted_seed_records": int(len(seeds)),
        "evidence_chain_rows": int(len(result)),
        "distinct_cbr_variables": int(result["source_local_concept_id"].nunique()),
        "distinct_cbr_subgroups": int(result["subgroup"].nunique()),
        "distinct_mapped_concepts": int(result["mapped_concept_id"].nunique()),
        "resolved_two_hop_paths": int(len(resolved_paths)),
        "variables_by_distance": {
            str(k): int(v) for k, v in result.groupby("min_levels_of_separation")["source_local_concept_id"].nunique().items()
        },
        "limitations": [
            "Some two-hop concept pairs have more than one valid hierarchical path; all resolved intermediate paths are retained rather than silently choosing one.",
            "A reachable descendant is a candidate, not an approved domain membership.",
            "Seeds marked ACCEPTED_WITH_CAVEAT require clinician or ontology review before production use.",
            "No non-taxonomic ontology relations or literature-derived variable links are included in this traversal.",
        ],
    }
    (args.output_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
