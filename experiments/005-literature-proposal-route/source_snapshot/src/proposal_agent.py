"""Constrained Qwen proposal client and deterministic evidence validation."""

from __future__ import annotations

import json
import os
import time
import urllib.request
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ENDPOINT = os.environ.get(
    "CBR_LLM_ENDPOINT", "http://127.0.0.1:11434/v1/chat/completions"
)
DEFAULT_MODEL = "qwen3.8:27b"

SYSTEM_PROMPT = """You are a bounded proposal agent for the CBR Graph Explorer.
You propose, but never approve, subgroup-to-domain memberships using only the supplied evidence.
Never invent variables, concept identifiers, evidence references, ontology paths, or research support.
CBR metadata, ontology paths, and research literature are independent evidence channels.
No ontology path is not evidence of clinical irrelevance. Graph connectivity is not automatically clinical relevance.
Lexical domain-seed candidates are not membership evidence and are intentionally absent.
Use only the supplied controlled relationship and component IDs.
Return exactly one JSON object and no markdown."""


def load_schema() -> dict[str, Any]:
    return json.loads(
        (PROJECT_ROOT / "schemas" / "domain_membership_decision.schema.json").read_text()
    )


def build_proposal_context(state: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Create a compact prompt object plus a validator-owned evidence registry."""
    components = json.loads((PROJECT_ROOT / "config" / "components.json").read_text())
    relationships = json.loads(
        (PROJECT_ROOT / "config" / "clinical_relationships.json").read_text()
    )
    registry: dict[str, Any] = {}
    variables = []
    paths_by_variable: dict[str, list[str]] = {}

    for index, path in enumerate(state.get("ontology_paths", []), start=1):
        ref = f"ONTOLOGY_PATH:{index}"
        registry[ref] = {"channel": "ONTOLOGY", "path": path}
        for variable_id in path.get("cbr_variable_ids", []):
            paths_by_variable.setdefault(variable_id, []).append(ref)

    for variable in state["evidence_bundle"]["variables"]:
        variable_id = variable["variable_id"]
        metadata_ref = f"VARIABLE_METADATA:{variable_id}"
        registry[metadata_ref] = {
            "channel": "CBR_METADATA",
            "variable_id": variable_id,
        }
        mappings = []
        mapping_refs = []
        for index, mapping in enumerate(variable["mapped_concepts"], start=1):
            ref = f"CBR_MAPPING:{variable_id}:{index}"
            registry[ref] = {
                "channel": "CBR_MAPPING",
                "variable_id": variable_id,
                "mapping": mapping,
            }
            mapping_refs.append(ref)
            mappings.append(
                {
                    "evidence_ref": ref,
                    "edge_role": mapping["edge_role"],
                    "relationship_id": mapping["relationship_id"],
                    "target_concept_id": mapping["target_concept_id"],
                    "target_concept_name": mapping["target_concept_name"],
                    "target_domain_id": mapping["target_domain_id"],
                    "target_concept_class_id": mapping["target_concept_class_id"],
                }
            )
        variables.append(
            {
                "variable_id": variable_id,
                "name": variable["variable_name"],
                "description": variable["variable_description"],
                "data_type": variable["data_type"],
                "unit": variable["unit"],
                "mappings": mappings,
                "available_evidence_refs": [metadata_ref] + mapping_refs + paths_by_variable.get(variable_id, []),
            }
        )

    context = {
        "task": "Propose whether this subgroup belongs to this domain and identify only the matching variables.",
        "domain": {
            key: state["domain"][key]
            for key in ("id", "label", "definition", "includes", "excludes")
        },
        "subgroup": state["evidence_bundle"]["subgroup"],
        "variables": variables,
        "ontology_summary": state["ontology_retrieval_summary"],
        "ontology_paths": [
            {"evidence_ref": f"ONTOLOGY_PATH:{index}", **path}
            for index, path in enumerate(state.get("ontology_paths", []), start=1)
        ],
        "research_literature": {
            "status": "NOT_PROVIDED",
            "evidence": [],
        },
        "controlled_components": components["components"],
        "controlled_relationships": relationships["relationships"],
        "output_schema": load_schema(),
        "output_rules": [
            "Use membership_id format membership:{subgroup_id}:{domain_id}.",
            "Use only variable IDs and evidence_refs supplied with that variable.",
            "If decision is PROPOSE_MEMBERSHIP, relationship must be a controlled relationship ID and matching_variables must be non-empty.",
            "Otherwise relationship must be null.",
            "Ontology status may be SUPPORTED only when at least one supplied ONTOLOGY_PATH evidence ref is used.",
            "Research status must be NOT_PROVIDED because no research evidence is supplied.",
            "Do not calculate a recommendation score.",
        ],
    }
    return context, registry


def call_qwen(
    context: dict[str, Any],
    endpoint: str = DEFAULT_ENDPOINT,
    model: str = DEFAULT_MODEL,
    prior_output: dict[str, Any] | None = None,
    validation_errors: list[str] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    instruction: dict[str, Any] = {"proposal_context": context}
    if prior_output is not None:
        instruction = {
            "instruction": "Repair the prior output. Change only what is necessary to satisfy every validation error.",
            "validation_errors": validation_errors or [],
            "prior_output": prior_output,
            "proposal_context": context,
        }
    payload = {
        "model": model,
        "temperature": 0,
        "max_tokens": 6000,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps(instruction, ensure_ascii=False)},
        ],
    }
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    started = time.perf_counter()
    with urllib.request.urlopen(request, timeout=900) as response:
        raw = json.load(response)
    content = raw["choices"][0]["message"]["content"].strip()
    parsed = json.loads(content)
    audit = {
        "model": model,
        "endpoint": endpoint,
        "latency_seconds": round(time.perf_counter() - started, 3),
        "usage": raw.get("usage", {}),
        "raw_content": content,
    }
    return parsed, audit


def validate_proposal(
    proposal: dict[str, Any],
    context: dict[str, Any],
    registry: dict[str, Any],
) -> list[str]:
    errors = sorted(
        error.message for error in Draft202012Validator(load_schema()).iter_errors(proposal)
    )
    subgroup_id = context["subgroup"]["subgroup_id"]
    domain_id = context["domain"]["id"]
    expected_membership_id = f"membership:{subgroup_id}:{domain_id}"
    variable_ids = {item["variable_id"] for item in context["variables"]}
    relationships = {item["id"] for item in context["controlled_relationships"]}
    components = {item["id"] for item in context["controlled_components"]}

    if proposal.get("subgroup_id") != subgroup_id:
        errors.append("subgroup_id does not match the supplied subgroup")
    if proposal.get("domain_id") != domain_id:
        errors.append("domain_id does not match the supplied domain")
    if proposal.get("membership_id") != expected_membership_id:
        errors.append(f"membership_id must equal {expected_membership_id}")

    decision = proposal.get("decision")
    matching = proposal.get("matching_variables", [])
    if decision == "PROPOSE_MEMBERSHIP":
        if proposal.get("relationship") not in relationships:
            errors.append("proposed relationship is not in the controlled vocabulary")
        if not matching:
            errors.append("PROPOSE_MEMBERSHIP requires at least one matching variable")
    elif proposal.get("relationship") is not None:
        errors.append("relationship must be null when membership is not proposed")

    seen = set()
    used_refs = set()
    for item in matching:
        variable_id = item.get("variable_id")
        if variable_id not in variable_ids:
            errors.append(f"unknown variable_id: {variable_id}")
        if variable_id in seen:
            errors.append(f"duplicate matching variable: {variable_id}")
        seen.add(variable_id)
        if item.get("component") not in components:
            errors.append(f"invalid component for {variable_id}")
        for ref in item.get("evidence_refs", []):
            used_refs.add(ref)
            evidence = registry.get(ref)
            if evidence is None:
                errors.append(f"unknown evidence_ref: {ref}")
            elif evidence.get("variable_id") not in (None, variable_id):
                errors.append(f"evidence_ref {ref} does not belong to {variable_id}")

    excluded = set(proposal.get("excluded_variable_ids", []))
    unknown_excluded = excluded - variable_ids
    if unknown_excluded:
        errors.append(f"unknown excluded variable IDs: {sorted(unknown_excluded)}")
    if excluded & seen:
        errors.append("a variable cannot be both matching and excluded")

    channels = proposal.get("evidence_channel_status", {})
    ontology_refs = {ref for ref in used_refs if registry.get(ref, {}).get("channel") == "ONTOLOGY"}
    if channels.get("ontology") == "SUPPORTED" and not ontology_refs:
        errors.append("ontology SUPPORTED requires at least one supplied ONTOLOGY_PATH evidence_ref")
    if not context["ontology_paths"] and channels.get("ontology") != "NO_PATH_FOUND":
        errors.append("ontology status must be NO_PATH_FOUND when no ontology paths were supplied")
    if channels.get("research_literature") != "NOT_PROVIDED":
        errors.append("research_literature status must be NOT_PROVIDED")
    policy = json.loads((PROJECT_ROOT / "config" / "agent_policy.json").read_text())
    confidence = proposal.get("agent_confidence")
    if isinstance(confidence, (int, float)):
        ontology_supported = channels.get("ontology") == "SUPPORTED"
        research_supported = channels.get("research_literature") == "SUPPORTED"
        if not ontology_supported and not research_supported:
            cap = float(policy["confidence_caps"]["metadata_only"])
            if confidence > cap:
                errors.append(
                    f"agent_confidence must not exceed {cap} when only CBR metadata/mappings support the proposal"
                )
    return sorted(set(errors))
