#!/usr/bin/env python3
"""Build a focused Cytoscape overlay from CBR mappings and experiment outputs."""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import pandas as pd

from prepare_cytoscape_networks import add_node, build_graph, text, write_csv, write_graphml


USEFUL_ROBOKOP_CANDIDATES = {
    "Overweight",
    "Elevated hemoglobin A1c",
    "Increased waist to hip ratio",
    "Abnormal circulating lipid concentration",
    "Elevated circulating creatinine concentration",
}


def load_artifacts(live_path: Path, gpaq_path: Path) -> list[dict]:
    live = json.loads(live_path.read_text(encoding="utf-8"))
    gpaq = json.loads(gpaq_path.read_text(encoding="utf-8"))
    artifacts = [case["artifact"] for case in live["cases"] if case.get("artifact")]
    artifacts.extend(case["artifact"] for case in gpaq["cases"] if case.get("artifact"))
    return artifacts


def resolve_literature_variable(variable_id: str, catalogue: pd.DataFrame, field_to_local: dict[str, str]) -> str | None:
    suffix = variable_id.split(":", 2)[-1]
    if suffix in field_to_local:
        return field_to_local[suffix]
    exact_name = catalogue[catalogue["source_local_concept_name"].astype(str).str.casefold() == suffix.casefold()]
    if not exact_name.empty:
        return str(int(exact_name.iloc[0]["source_local_concept_id"]))
    return None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalogue", required=True, type=Path)
    parser.add_argument("--codebook", required=True, type=Path)
    parser.add_argument("--literature-live", required=True, type=Path)
    parser.add_argument("--literature-gpaq", required=True, type=Path)
    parser.add_argument("--robokop-matches", required=True, type=Path)
    parser.add_argument("--robokop-review", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()

    catalogue = pd.read_excel(args.catalogue, sheet_name="Semantic Edges")
    codebook = json.loads(args.codebook.read_text(encoding="utf-8"))
    variable_to_local = {
        item["variableId"]: str(item["localConceptId"])
        for item in codebook["variables"]
        if item.get("variableId") and item.get("localConceptId") is not None
    }
    local_to_variable = {
        str(item["localConceptId"]): item
        for item in codebook["variables"]
        if item.get("localConceptId") is not None
    }
    field_to_local = {
        item["sourceFieldName"]: str(item["localConceptId"])
        for item in codebook["cohortFields"]
        if item.get("sourceFieldName") and item.get("localConceptId") is not None
    }

    artifacts = load_artifacts(args.literature_live, args.literature_gpaq)
    literature_edges: dict[tuple[str, str, str], dict[str, set[str]]] = defaultdict(
        lambda: {"records": set(), "references": set(), "relevance": set(), "rationales": set()}
    )
    unresolved_literature_ids: set[str] = set()
    group_specs = (
        ("supporting_evidence", "LITERATURE_SUPPORTS", "SUPPORTS_RELATIONSHIP"),
        ("counterevidence", "LITERATURE_DOES_NOT_SUPPORT", "DOES_NOT_SUPPORT"),
        ("mixed_evidence", "LITERATURE_MIXED", "MIXED"),
    )
    selected_local_ids: set[str] = set()
    for artifact in artifacts:
        domain_id = artifact["domain_id"].replace("domain:", "")
        for group_name, edge_role, polarity in group_specs:
            for evidence in artifact.get(group_name, []):
                for variable_id in evidence.get("supported_variable_ids", []):
                    local_id = resolve_literature_variable(variable_id, catalogue, field_to_local)
                    if local_id is None:
                        unresolved_literature_ids.add(variable_id)
                        continue
                    selected_local_ids.add(local_id)
                    key = (local_id, domain_id, edge_role)
                    literature_edges[key]["records"].add(text(evidence.get("record_id")))
                    literature_edges[key]["references"].add(text(evidence.get("evidence_ref")))
                    literature_edges[key]["relevance"].add(text(evidence.get("relevance")))
                    literature_edges[key]["rationales"].add(text(evidence.get("rationale")))

    robokop_matches = list(csv.DictReader(args.robokop_matches.open(encoding="utf-8")))
    robokop_review = {
        row["candidate_id"]: row
        for row in csv.DictReader(args.robokop_review.open(encoding="utf-8"))
        if row["candidate_name"] in USEFUL_ROBOKOP_CANDIDATES
    }
    useful_matches = [
        row
        for row in robokop_matches
        if row["candidate_name"] in USEFUL_ROBOKOP_CANDIDATES and row["variable_id"] in variable_to_local
    ]
    for row in useful_matches:
        selected_local_ids.add(variable_to_local[row["variable_id"]])

    bp_rows = catalogue[
        (catalogue["dataset"] == "Clinical Assessment")
        & (catalogue["subgroup"] == "Blood Pressure Measurement")
    ]
    selected_local_ids.update(str(int(value)) for value in bp_rows["source_local_concept_id"].unique())

    selected_rows = catalogue[
        catalogue["source_local_concept_id"].apply(lambda value: str(int(value)) in selected_local_ids)
    ].copy()
    nodes, edges = build_graph(selected_rows, include_context=False)
    node_index = {node["id"]: node for node in nodes}
    for local_id in sorted(selected_local_ids):
        node_id = f"CBR:{local_id}"
        if node_id in node_index:
            continue
        variable = local_to_variable.get(local_id, {})
        add_node(
            node_index,
            node_id,
            label=text(variable.get("label")) or f"CBR local concept {local_id}",
            node_type="CBR_LOCAL_CONCEPT",
            concept_id=local_id,
            vocabulary="CBR",
            dataset=text(variable.get("dataset")),
            subgroup="",
            cohorts="",
            description=text(variable.get("description")),
            datatype=text(variable.get("type")),
            value_range="",
            response_set="",
            cdm_table=text(variable.get("table")),
            is_active="",
        )

    domain_node = "DOMAIN:cardiometabolic_health"
    add_node(
        node_index,
        domain_node,
        label="Cardiometabolic Health",
        node_type="DOMAIN",
        concept_id="",
        vocabulary="CBR_DOMAIN_PROPOSAL",
        dataset="",
        subgroup="",
        cohorts="",
        description="Predefined CBR discovery domain",
        datatype="",
        value_range="",
        response_set="",
        cdm_table="",
        is_active="",
    )

    edge_number = len(edges)
    for (local_id, _domain_id, edge_role), evidence in sorted(literature_edges.items()):
        edge_number += 1
        edges.append(
            {
                "id": f"overlay:literature:{edge_number}",
                "source": f"CBR:{local_id}",
                "target": domain_node,
                "interaction": edge_role,
                "relationship_label": edge_role.replace("_", " ").title(),
                "relationship_concept_id": "",
                "edge_role": edge_role,
                "mapping_source_file": "Experiment 005 literature proposal route",
                "edge_family": "NON_ONTOLOGY_PROPOSAL",
                "proposal_status": "VALIDATED_ARTIFACT_NOT_CLINICIAN_APPROVED",
                "evidence_route": "LITERATURE",
                "evidence_records": " | ".join(sorted(evidence["records"])),
                "evidence_references": " | ".join(sorted(evidence["references"])),
                "evidence_relevance": " | ".join(sorted(evidence["relevance"])),
                "evidence_summary": " | ".join(sorted(evidence["rationales"])),
            }
        )

    diabetes_node = "MONDO:0005015"
    add_node(
        node_index,
        diabetes_node,
        label="Diabetes mellitus",
        node_type="EXTERNAL_KG_ROOT",
        concept_id="MONDO:0005015",
        vocabulary="MONDO",
        dataset="",
        subgroup="",
        cohorts="",
        description="ROBOKOP query root used in Experiment 004",
        datatype="",
        value_range="",
        response_set="",
        cdm_table="",
        is_active="",
    )
    used_candidate_ids: set[str] = set()
    for row in useful_matches:
        candidate_id = row["candidate_id"]
        candidate_node = candidate_id
        add_node(
            node_index,
            candidate_node,
            label=row["candidate_name"],
            node_type="EXTERNAL_KG_CONCEPT",
            concept_id=candidate_id,
            vocabulary="HPO",
            dataset="",
            subgroup="",
            cohorts="",
            description="ROBOKOP phenotype proposal retained for the visualization pilot",
            datatype="",
            value_range="",
            response_set="",
            cdm_table="",
            is_active="",
        )
        review = robokop_review.get(candidate_id, {})
        if candidate_id not in used_candidate_ids:
            used_candidate_ids.add(candidate_id)
            edge_number += 1
            edges.append(
                {
                    "id": f"overlay:robokop-path:{edge_number}",
                    "source": diabetes_node,
                    "target": candidate_node,
                    "interaction": "ROBOKOP_HAS_PHENOTYPE",
                    "relationship_label": "ROBOKOP has phenotype proposal",
                    "relationship_concept_id": "",
                    "edge_role": "EXTERNAL_KG_PROPOSAL",
                    "mapping_source_file": "Experiment 004 ROBOKOP discovery utility",
                    "edge_family": "NON_ONTOLOGY_PROPOSAL",
                    "proposal_status": "EXTERNAL_KG_PROPOSAL",
                    "evidence_route": "ROBOKOP",
                    "evidence_records": text(review.get("publications")),
                    "evidence_references": text(review.get("primary_sources")),
                    "evidence_relevance": "UNRANKED",
                    "evidence_summary": "Candidate returned through ROBOKOP support graph",
                }
            )
        edge_number += 1
        edges.append(
            {
                "id": f"overlay:robokop-cbr:{edge_number}",
                "source": candidate_node,
                "target": f"CBR:{variable_to_local[row['variable_id']]}",
                "interaction": "PROPOSED_CBR_MATCH",
                "relationship_label": "Proposed CBR match",
                "relationship_concept_id": "",
                "edge_role": "CBR_MATCH_PROPOSAL",
                "mapping_source_file": "Experiment 004 lexical and alias screen",
                "edge_family": "NON_ONTOLOGY_PROPOSAL",
                "proposal_status": "REQUIRES_REVIEW",
                "evidence_route": "ROBOKOP_TO_CBR_LEXICAL_SCREEN",
                "evidence_records": text(review.get("publications")),
                "evidence_references": text(review.get("primary_sources")),
                "evidence_relevance": "PROPOSAL_ONLY",
                "evidence_summary": f"Matched on reviewed term: {row['matched_term']}",
            }
        )

    all_edge_fields = []
    for edge in edges:
        for key in edge:
            if key not in all_edge_fields:
                all_edge_fields.append(key)
    for edge in edges:
        for key in all_edge_fields:
            edge.setdefault(key, "")

    final_nodes = list(node_index.values())
    args.output_dir.mkdir(parents=True, exist_ok=True)
    stem = "cardiometabolic_evidence_overlay_pilot"
    write_csv(args.output_dir / f"{stem}_nodes.csv", final_nodes)
    write_csv(args.output_dir / f"{stem}_edges.csv", edges)
    write_graphml(args.output_dir / f"{stem}.graphml", final_nodes, edges)

    # Cytoscape releases differ in how strictly their GraphML/Jackson adapters
    # handle namespaced identifiers and large evidence properties.  Emit a
    # conservative compatibility file with simple XML IDs and bounded scalar
    # attributes while retaining the identifiers needed to trace every node.
    safe_id_map = {node["id"]: f"node_{index:04d}" for index, node in enumerate(final_nodes, start=1)}
    safe_nodes = [
        {
            "id": safe_id_map[node["id"]],
            "label": node.get("label", ""),
            "node_type": node.get("node_type", ""),
            "source_identifier": node.get("id", ""),
            "concept_id": node.get("concept_id", ""),
            "vocabulary": node.get("vocabulary", ""),
            "dataset": node.get("dataset", ""),
            "subgroup": node.get("subgroup", ""),
            "description": node.get("description", "")[:500],
        }
        for node in final_nodes
    ]
    safe_edges = [
        {
            "id": f"edge_{index:04d}",
            "source": safe_id_map[edge["source"]],
            "target": safe_id_map[edge["target"]],
            "interaction": edge.get("interaction", ""),
            "relationship_label": edge.get("relationship_label", ""),
            "edge_role": edge.get("edge_role", ""),
            "edge_family": edge.get("edge_family", ""),
            "evidence_route": edge.get("evidence_route", ""),
            "proposal_status": edge.get("proposal_status", ""),
            "evidence_records": edge.get("evidence_records", "")[:1000],
            "source_reference": edge.get("mapping_source_file", ""),
        }
        for index, edge in enumerate(edges, start=1)
    ]
    safe_stem = f"{stem}_cytoscape_compatible"
    write_csv(args.output_dir / f"{safe_stem}_nodes.csv", safe_nodes)
    write_csv(args.output_dir / f"{safe_stem}_edges.csv", safe_edges)
    write_graphml(args.output_dir / f"{safe_stem}.graphml", safe_nodes, safe_edges)
    cyjs = {
        "format_version": "1.0",
        "generated_by": "CBR graph explorer research",
        "target_cytoscapejs_version": "~3.0",
        "data": {
            "name": "CBR cardiometabolic evidence overlay",
            "shared_name": "CBR cardiometabolic evidence overlay",
        },
        "elements": {
            "nodes": [
                {
                    "data": {
                        **{key: value for key, value in node.items() if key != "label"},
                        "name": node["label"],
                        "shared_name": node["label"],
                        "label": node["label"],
                    }
                }
                for node in safe_nodes
            ],
            "edges": [
                {
                    "data": {
                        **edge,
                        "name": f"{edge['source']} ({edge['interaction']}) {edge['target']}",
                        "shared_name": f"{edge['source']} ({edge['interaction']}) {edge['target']}",
                    }
                }
                for edge in safe_edges
            ],
        },
    }
    (args.output_dir / f"{safe_stem}.cyjs").write_text(
        json.dumps(cyjs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    summary = {
        "nodes": len(final_nodes),
        "edges": len(edges),
        "selected_cbr_local_concepts": len(selected_local_ids),
        "blood_pressure_local_concepts": int(bp_rows["source_local_concept_id"].nunique()),
        "literature_proposal_edges": sum(1 for edge in edges if edge.get("evidence_route") == "LITERATURE"),
        "robokop_path_edges": sum(1 for edge in edges if edge.get("edge_role") == "EXTERNAL_KG_PROPOSAL"),
        "robokop_cbr_match_edges": sum(1 for edge in edges if edge.get("edge_role") == "CBR_MATCH_PROPOSAL"),
        "unresolved_literature_variable_ids": sorted(unresolved_literature_ids),
        "warning": "All non-ontology edges are proposals. None is a clinician-approved truth claim.",
    }
    (args.output_dir / f"{stem}_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
