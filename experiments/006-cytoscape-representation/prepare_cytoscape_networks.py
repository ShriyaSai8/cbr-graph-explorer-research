#!/usr/bin/env python3
"""Create Cytoscape-ready graph exports from the CBR semantic mapping catalogue."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import pandas as pd


GRAPHML_NS = "http://graphml.graphdrawing.org/xmlns"
ET.register_namespace("", GRAPHML_NS)


def text(value: object) -> str:
    if pd.isna(value):
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value).strip()


def integer_id(value: object) -> str:
    if pd.isna(value):
        return ""
    return str(int(value))


def stable_token(value: str) -> str:
    return hashlib.sha1(value.encode("utf-8")).hexdigest()[:12]


def relation_type(label: str) -> str:
    normalized = re.sub(r"[^A-Za-z0-9]+", "_", label).strip("_").upper()
    return normalized or "RELATED_TO"


def add_node(nodes: dict[str, dict[str, str]], node_id: str, **attrs: str) -> None:
    record = {"id": node_id, **{key: text(value) for key, value in attrs.items()}}
    existing = nodes.get(node_id)
    if existing is None:
        nodes[node_id] = record
        return
    for key, value in record.items():
        if value and not existing.get(key):
            existing[key] = value


def build_graph(rows: pd.DataFrame, include_context: bool) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    nodes: dict[str, dict[str, str]] = {}
    edges: list[dict[str, str]] = []

    for row_number, row in rows.reset_index(drop=True).iterrows():
        local_id = integer_id(row["source_local_concept_id"])
        mapped_id = integer_id(row["mapped_concept_id"])
        local_node = f"CBR:{local_id}"
        mapped_node = f"OMOP:{mapped_id}"

        add_node(
            nodes,
            local_node,
            label=text(row["source_local_concept_name"]),
            node_type="CBR_LOCAL_CONCEPT",
            concept_id=local_id,
            vocabulary="CBR",
            dataset=text(row["dataset"]),
            subgroup=text(row["subgroup"]),
            cohorts=text(row["cohorts"]),
            description=text(row["source_field_description"]),
            datatype=text(row["source_field_dtype"]),
            value_range=text(row["source_field_range"]),
            response_set=text(row["source_field_response"]),
            cdm_table=text(row["cdm_table"]),
            is_active=text(row["is_active"]),
        )
        add_node(
            nodes,
            mapped_node,
            label=text(row["mapped_concept_name"]),
            node_type="MAPPED_CONCEPT",
            concept_id=mapped_id,
            vocabulary=text(row["mapped_vocabulary_expected"]),
            dataset="",
            subgroup="",
            cohorts="",
            description="",
            datatype="",
            value_range="",
            response_set="",
            cdm_table="",
            is_active="",
        )

        relationship_label = text(row["relationship_name"])
        edges.append(
            {
                "id": f"mapping:{row_number + 1}",
                "source": local_node,
                "target": mapped_node,
                "interaction": relation_type(relationship_label),
                "relationship_label": relationship_label,
                "relationship_concept_id": integer_id(row["relationship_concept_id"]),
                "edge_role": text(row["edge_role"]),
                "mapping_source_file": text(row["mapping_source_file"]),
                "edge_family": "SEMANTIC_MAPPING",
            }
        )

        if not include_context:
            continue

        dataset = text(row["dataset"])
        subgroup = text(row["subgroup"])
        dataset_node = f"DATASET:{stable_token(dataset)}"
        subgroup_key = f"{dataset}\u241f{subgroup}"
        subgroup_node = f"SUBGROUP:{stable_token(subgroup_key)}"
        add_node(
            nodes,
            dataset_node,
            label=dataset,
            node_type="DATASET",
            concept_id="",
            vocabulary="CBR_METADATA",
            dataset=dataset,
            subgroup="",
            cohorts="",
            description="",
            datatype="",
            value_range="",
            response_set="",
            cdm_table="",
            is_active="",
        )
        add_node(
            nodes,
            subgroup_node,
            label=subgroup,
            node_type="SUBGROUP",
            concept_id="",
            vocabulary="CBR_METADATA",
            dataset=dataset,
            subgroup=subgroup,
            cohorts="",
            description="",
            datatype="",
            value_range="",
            response_set="",
            cdm_table="",
            is_active="",
        )

    if include_context:
        seen_context_edges: set[tuple[str, str, str]] = set()
        for row in rows.to_dict("records"):
            dataset = text(row["dataset"])
            subgroup = text(row["subgroup"])
            local_id = integer_id(row["source_local_concept_id"])
            dataset_node = f"DATASET:{stable_token(dataset)}"
            subgroup_key = f"{dataset}␟{subgroup}"
            subgroup_node = f"SUBGROUP:{stable_token(subgroup_key)}"
            local_node = f"CBR:{local_id}"
            for source, target, interaction in (
                (dataset_node, subgroup_node, "CONTAINS_SUBGROUP"),
                (subgroup_node, local_node, "CONTAINS_LOCAL_CONCEPT"),
            ):
                key = (source, target, interaction)
                if key in seen_context_edges:
                    continue
                seen_context_edges.add(key)
                edges.append(
                    {
                        "id": f"context:{len(seen_context_edges)}",
                        "source": source,
                        "target": target,
                        "interaction": interaction,
                        "relationship_label": interaction.replace("_", " ").title(),
                        "relationship_concept_id": "",
                        "edge_role": "CONTEXT",
                        "mapping_source_file": "CBR semantic mapping catalogue",
                        "edge_family": "CBR_STRUCTURE",
                    }
                )

    return list(nodes.values()), edges


def write_csv(path: Path, records: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(records[0]) if records else []
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)


def write_graphml(path: Path, nodes: list[dict[str, str]], edges: list[dict[str, str]]) -> None:
    node_attrs = [key for key in nodes[0] if key != "id"]
    edge_attrs = [key for key in edges[0] if key not in {"id", "source", "target"}]
    graphml = ET.Element(f"{{{GRAPHML_NS}}}graphml")
    for index, attr in enumerate(node_attrs):
        ET.SubElement(
            graphml,
            f"{{{GRAPHML_NS}}}key",
            id=f"n{index}",
            **{"for": "node", "attr.name": attr, "attr.type": "string"},
        )
    for index, attr in enumerate(edge_attrs):
        ET.SubElement(
            graphml,
            f"{{{GRAPHML_NS}}}key",
            id=f"e{index}",
            **{"for": "edge", "attr.name": attr, "attr.type": "string"},
        )
    graph = ET.SubElement(graphml, f"{{{GRAPHML_NS}}}graph", id="CBR", edgedefault="directed")
    for node in nodes:
        element = ET.SubElement(graph, f"{{{GRAPHML_NS}}}node", id=node["id"])
        for index, attr in enumerate(node_attrs):
            data = ET.SubElement(element, f"{{{GRAPHML_NS}}}data", key=f"n{index}")
            data.text = node.get(attr, "")
    for edge in edges:
        element = ET.SubElement(
            graph,
            f"{{{GRAPHML_NS}}}edge",
            id=edge["id"],
            source=edge["source"],
            target=edge["target"],
        )
        for index, attr in enumerate(edge_attrs):
            data = ET.SubElement(element, f"{{{GRAPHML_NS}}}data", key=f"e{index}")
            data.text = edge.get(attr, "")
    ET.indent(graphml, space="  ")
    ET.ElementTree(graphml).write(path, encoding="utf-8", xml_declaration=True)


def export_variant(output_dir: Path, name: str, rows: pd.DataFrame, include_context: bool) -> dict[str, object]:
    nodes, edges = build_graph(rows, include_context=include_context)
    write_csv(output_dir / f"{name}_nodes.csv", nodes)
    write_csv(output_dir / f"{name}_edges.csv", edges)
    write_graphml(output_dir / f"{name}.graphml", nodes, edges)
    return {
        "name": name,
        "source_rows": len(rows),
        "nodes": len(nodes),
        "edges": len(edges),
        "node_types": dict(Counter(node["node_type"] for node in nodes)),
        "edge_roles": dict(Counter(edge["edge_role"] for edge in edges)),
        "datasets": sorted(rows["dataset"].dropna().unique().tolist()),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalogue", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()

    rows = pd.read_excel(args.catalogue, sheet_name="Semantic Edges")
    required = {
        "source_local_concept_id",
        "source_local_concept_name",
        "mapped_concept_id",
        "mapped_concept_name",
        "relationship_name",
        "edge_role",
        "dataset",
        "subgroup",
    }
    missing = required.difference(rows.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    if rows[list(required)].isna().any().any():
        raise ValueError("Required graph fields contain blank values")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    clinical_datasets = {
        "Autonomic Function Test",
        "Blood Biochemistry",
        "Clinical Assessment",
        "Gait Assessment",
        "Spirometry",
    }
    clinical_rows = rows[rows["dataset"].isin(clinical_datasets)].copy()
    tutorial_subgroups = {
        ("Autonomic Function Test", "Resting"),
        ("Blood Biochemistry", "Glucose Profile"),
        ("Blood Biochemistry", "Lipid Profile"),
        ("Clinical Assessment", "Blood Pressure Measurement"),
        ("Clinical Assessment", "Body Physical Examination"),
        ("Clinical Assessment", "Grip Strength Examination"),
        ("Clinical Assessment", "Lower Limb Strength Examination"),
        ("Gait Assessment", "Left Leg"),
        ("Gait Assessment", "Right Leg"),
        ("Gait Assessment", "Total"),
    }
    tutorial_rows = rows[
        rows.apply(lambda row: (text(row["dataset"]), text(row["subgroup"])) in tutorial_subgroups, axis=1)
    ].copy()

    summaries = [
        export_variant(args.output_dir, "mapping_only_full", rows, include_context=False),
        export_variant(args.output_dir, "contextual_full", rows, include_context=True),
        export_variant(args.output_dir, "contextual_clinical_pilot", clinical_rows, include_context=True),
        export_variant(args.output_dir, "contextual_tutorial_pilot", tutorial_rows, include_context=True),
    ]
    summary = {
        "source_catalogue": str(args.catalogue.resolve()),
        "semantic_rule": (
            "Every semantic mapping edge begins at the CBR local concept. Maps To is the primary mapping; "
            "all other mapping relationships are qualifiers."
        ),
        "variants": summaries,
    }
    (args.output_dir / "export_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
