"""LangGraph beta workflow for independent literature evidence generation."""

from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from .domain_retrieval_graph import _load_domain
from .evidence_bundle_graph import load_subgroup_and_variables
from .research_agent import (
    _config,
    build_pubmed_queries,
    build_screening_context,
    call_research_llm,
    fetch_pubmed_records,
    make_evidence_artifact,
    merge_literature_records,
    search_pubmed,
    search_europe_pmc,
    validate_research_output,
)


class ResearchAgentState(TypedDict, total=False):
    subgroup_id: str
    domain_id: str
    subgroup: dict[str, Any]
    variables: list[dict[str, Any]]
    domain: dict[str, Any]
    queries: list[str]
    search_audit: list[dict[str, Any]]
    pmids: list[str]
    pubmed_records: list[dict[str, Any]]
    screening_context: dict[str, Any]
    research_output: dict[str, Any]
    validation_errors: list[str]
    model_audit: list[dict[str, Any]]
    attempt_count: int
    research_evidence_artifact: dict[str, Any]


def load_domain(state: ResearchAgentState) -> dict[str, Any]:
    return {"domain": _load_domain(state["domain_id"])}


def prepare_queries(state: ResearchAgentState) -> dict[str, Any]:
    return {"queries": build_pubmed_queries(state["subgroup"], state["variables"], state["domain"])}


def retrieve_pmids(state: ResearchAgentState) -> dict[str, Any]:
    pmids, audit = search_pubmed(state["queries"])
    return {"pmids": pmids, "search_audit": audit}


def retrieve_records(state: ResearchAgentState) -> dict[str, Any]:
    pubmed = fetch_pubmed_records(state["pmids"])
    europe_pmc, europe_audit = search_europe_pmc(state["queries"])
    # Balanced quotas prevent one database from consuming the complete LLM budget.
    per_source = int(_config()["maximum_articles_per_source_for_llm"])
    records = merge_literature_records(pubmed[:per_source], europe_pmc[:per_source])
    return {"pubmed_records": records, "search_audit": state["search_audit"] + europe_audit}


def prepare_screening(state: ResearchAgentState) -> dict[str, Any]:
    return {
        "screening_context": build_screening_context(
            state["subgroup"], state["variables"], state["domain"], state["pubmed_records"]
        )
    }


def screen_records(state: ResearchAgentState) -> dict[str, Any]:
    output, audit = call_research_llm(state["screening_context"])
    return {"research_output": output, "model_audit": [audit], "attempt_count": 1}


def validate_screening(state: ResearchAgentState) -> dict[str, Any]:
    errors = validate_research_output(state["research_output"], state["screening_context"])
    audit = list(state.get("model_audit", []))
    if audit:
        audit[-1] = {**audit[-1], "validation_errors_after_attempt": errors}
    return {"validation_errors": errors, "model_audit": audit}


def repair_screening(state: ResearchAgentState) -> dict[str, Any]:
    output, audit = call_research_llm(
        state["screening_context"], state["research_output"], state["validation_errors"]
    )
    return {
        "research_output": output,
        "model_audit": state.get("model_audit", []) + [audit],
        "attempt_count": state.get("attempt_count", 1) + 1,
    }


def route_validation(state: ResearchAgentState) -> str:
    if not state["validation_errors"] or state.get("attempt_count", 0) >= 2:
        return "finalize"
    return "repair"


def finalize(state: ResearchAgentState) -> dict[str, Any]:
    return {
        "research_evidence_artifact": make_evidence_artifact(
            state["research_output"], state["screening_context"], state["queries"],
            state["search_audit"], state.get("model_audit", []), state["validation_errors"]
        )
    }


def build_graph():
    graph = StateGraph(ResearchAgentState)
    graph.add_node("load_subgroup_and_variables", load_subgroup_and_variables)
    graph.add_node("load_domain", load_domain)
    graph.add_node("prepare_queries", prepare_queries)
    graph.add_node("search_pubmed", retrieve_pmids)
    graph.add_node("fetch_pubmed_records", retrieve_records)
    graph.add_node("prepare_screening", prepare_screening)
    graph.add_node("screen_with_qwen", screen_records)
    graph.add_node("validate_claims", validate_screening)
    graph.add_node("repair_claims", repair_screening)
    graph.add_node("finalize_evidence", finalize)
    graph.add_edge(START, "load_subgroup_and_variables")
    graph.add_edge("load_subgroup_and_variables", "load_domain")
    graph.add_edge("load_domain", "prepare_queries")
    graph.add_edge("prepare_queries", "search_pubmed")
    graph.add_edge("search_pubmed", "fetch_pubmed_records")
    graph.add_edge("fetch_pubmed_records", "prepare_screening")
    graph.add_edge("prepare_screening", "screen_with_qwen")
    graph.add_edge("screen_with_qwen", "validate_claims")
    graph.add_conditional_edges("validate_claims", route_validation, {"repair": "repair_claims", "finalize": "finalize_evidence"})
    graph.add_edge("repair_claims", "validate_claims")
    graph.add_edge("finalize_evidence", END)
    return graph.compile()
