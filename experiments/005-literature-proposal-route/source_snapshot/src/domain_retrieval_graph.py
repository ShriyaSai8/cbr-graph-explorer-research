"""LangGraph nodes for lexical domain grounding and bounded ontology traversal."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from langgraph.graph import END, START, StateGraph

from .athena_retrieval import AthenaRetriever, TraversalRule
from .evidence_bundle_graph import EvidenceBundleState, assemble_evidence_bundle, load_mapped_concepts, load_subgroup_and_variables


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class DomainRetrievalState(EvidenceBundleState, total=False):
    domain_id: str
    domain: dict[str, Any]
    lexical_candidates: list[dict[str, Any]]
    lexical_retrieval_summary: dict[str, Any]
    ontology_paths: list[dict[str, Any]]
    ontology_retrieval_summary: dict[str, Any]


def _load_domain(domain_id: str) -> dict[str, Any]:
    config = json.loads((PROJECT_ROOT / "config" / "domains.json").read_text())
    domain = next((item for item in config["domains"] if item["id"] == domain_id), None)
    if domain is None:
        raise ValueError(f"Unknown domain_id: {domain_id}")
    return domain


def retrieve_lexical_domain_candidates(state: DomainRetrievalState) -> dict[str, Any]:
    """Node 4: resolve configured domain terms against indexed SNOMED names/synonyms."""
    domain = _load_domain(state["domain_id"])
    query_config = json.loads(
        (PROJECT_ROOT / "config" / "domain_seed_queries.json").read_text()
    )
    configured = next(
        (item for item in query_config["domains"] if item["domain_id"] == state["domain_id"]),
        {"facets": []},
    )
    retriever = AthenaRetriever()
    candidates = []
    facet_summaries = []
    for facet in configured["facets"]:
        by_concept: dict[int, dict[str, Any]] = {}
        raw_count = 0
        for term in facet["search_terms"]:
            for result in retriever.search_concepts(term, configured.get("candidate_limit_per_query", 25)):
                raw_count += 1
                concept_id = int(result["concept_id"])
                lexical_score = float(result["score"])
                domain_match = result["domain_id"] in facet.get("preferred_domain_ids", [])
                class_match = result["concept_class_id"] in facet.get("preferred_concept_classes", [])
                standard_match = result["standard_concept"] == "S"
                ranked_score = round(
                    lexical_score * 0.65
                    + float(domain_match) * 0.15
                    + float(class_match) * 0.15
                    + float(standard_match) * 0.05,
                    4,
                )
                existing = by_concept.get(concept_id)
                if existing is None:
                    existing = {
                        "facet_id": facet["id"],
                        "facet_label": facet["label"],
                        **result,
                        "score": lexical_score,
                        "domain_preference_match": domain_match,
                        "class_preference_match": class_match,
                        "standard_concept_match": standard_match,
                        "ranked_score": ranked_score,
                        "matched_queries": [],
                        "matched_terms": [],
                        "match_types": [],
                    }
                    by_concept[concept_id] = existing
                elif ranked_score > existing["ranked_score"]:
                    for key, value in result.items():
                        existing[key] = value
                    existing["score"] = lexical_score
                    existing["domain_preference_match"] = domain_match
                    existing["class_preference_match"] = class_match
                    existing["standard_concept_match"] = standard_match
                    existing["ranked_score"] = ranked_score
                existing["matched_queries"].append(term)
                existing["matched_terms"].append(result["matched_term"])
                existing["match_types"].append(result["match_type"])

        unique = list(by_concept.values())
        for item in unique:
            item["matched_queries"] = sorted(set(item["matched_queries"]))
            item["matched_terms"] = sorted(set(item["matched_terms"]))
            item["match_types"] = sorted(set(item["match_types"]))
        unique.sort(
            key=lambda item: (
                -item["ranked_score"],
                -int(any(kind.startswith("EXACT") for kind in item["match_types"])),
                item["concept_name"],
            )
        )
        retained = unique[: configured.get("proposal_limit_per_facet", 5)]
        candidates.extend(retained)
        facet_summaries.append(
            {
                "facet_id": facet["id"],
                "query_count": len(facet["search_terms"]),
                "raw_candidate_rows": raw_count,
                "unique_concept_count": len(unique),
                "retained_candidate_count": len(retained),
            }
        )
    return {
        "domain": domain,
        "lexical_candidates": candidates,
        "lexical_retrieval_summary": {
            "method": "exact_synonym_and_trigram_lookup",
            "embedding_used": False,
            "ranking_formula": "0.65*lexical_score + 0.15*preferred_domain + 0.15*preferred_concept_class + 0.05*standard_concept",
            "facets": facet_summaries,
            "retained_candidate_count": len(candidates),
        },
    }


def retrieve_bounded_ontology_paths(state: DomainRetrievalState) -> dict[str, Any]:
    """Node 5: connect approved seeds to the subgroup's mapped SNOMED concepts."""
    policy = json.loads(
        (PROJECT_ROOT / "config" / "ontology_relationship_policy.json").read_text()
    )
    rules = [
        TraversalRule(item["relationship_id"], item["status"], float(item["initial_weight"]))
        for item in policy["relationships"]
        if item["status"] in {"ALLOW", "ALLOW_FOR_PILOT"}
    ]
    seeds = [
        item["omop_concept_id"]
        for item in state["domain"].get("panel_seeds", [])
        if item.get("identifier_status") == "RESOLVED_LOCAL_ATHENA"
    ]
    targets = {
        int(edge["target_concept_id"])
        for edge in state["semantic_edges"]
        if edge["target_concept_id"]
        and edge["target_vocabulary_id"] == "SNOMED"
        and edge["edge_role"] == "PRIMARY_MAPPING"
    }
    paths = AthenaRetriever().traverse_to_targets(
        seeds, targets, rules, policy.get("default_max_path_length", 2)
    )
    variables_by_target: dict[int, list[str]] = {}
    for variable in state["evidence_bundle"]["variables"]:
        for mapping in variable["mapped_concepts"]:
            if mapping["target_concept_id"]:
                variables_by_target.setdefault(int(mapping["target_concept_id"]), []).append(variable["variable_id"])
    for path in paths:
        path["cbr_variable_ids"] = sorted(set(variables_by_target.get(path["target_concept_id"], [])))
    return {
        "ontology_paths": paths,
        "ontology_retrieval_summary": {
            "seed_count": len(seeds),
            "primary_cbr_target_count": len(targets),
            "qualifiers_used_as_targets": False,
            "permitted_relationships": [rule.relationship_id for rule in rules],
            "max_hops": policy.get("default_max_path_length", 2),
            "retained_path_count": len(paths),
            "zero_path_interpretation": (
                "No permitted bounded path connects the approved seeds to this subgroup's primary mapped concepts. This is not evidence of clinical irrelevance."
                if not paths
                else None
            ),
        },
    }


def build_graph():
    graph = StateGraph(DomainRetrievalState)
    graph.add_node("load_subgroup_and_variables", load_subgroup_and_variables)
    graph.add_node("load_mapped_concepts", load_mapped_concepts)
    graph.add_node("assemble_evidence_bundle", assemble_evidence_bundle)
    graph.add_node("retrieve_lexical_domain_candidates", retrieve_lexical_domain_candidates)
    graph.add_node("retrieve_bounded_ontology_paths", retrieve_bounded_ontology_paths)
    graph.add_edge(START, "load_subgroup_and_variables")
    graph.add_edge("load_subgroup_and_variables", "load_mapped_concepts")
    graph.add_edge("load_mapped_concepts", "assemble_evidence_bundle")
    graph.add_edge("assemble_evidence_bundle", "retrieve_lexical_domain_candidates")
    graph.add_edge("retrieve_lexical_domain_candidates", "retrieve_bounded_ontology_paths")
    graph.add_edge("retrieve_bounded_ontology_paths", END)
    return graph.compile()
