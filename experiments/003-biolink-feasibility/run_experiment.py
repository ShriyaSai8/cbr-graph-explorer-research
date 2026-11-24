#!/usr/bin/env python3
"""Evaluate explicit CBR-to-Biolink mapping hypotheses against the Biolink schema."""

from __future__ import annotations

import argparse
import importlib.metadata
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from bmt import Toolkit


EXPERIMENT_DIR = Path(__file__).resolve().parent
DEFAULT_INPUT = EXPERIMENT_DIR / "input" / "pulse_bp_lying_systolic_right_arm.json"
DEFAULT_OUTPUT = EXPERIMENT_DIR / "output" / "biolink_feasibility_report.json"
TRANSLATOR_PREFIX_BY_ATHENA_VOCABULARY = {
    "SNOMED": "SNOMEDCT",
    "LOINC": "LOINC",
    "UCUM": "UCUM",
}


def normalize_element(element: Any) -> dict[str, Any] | None:
    """Return a small, JSON-safe description of a Biolink element."""
    if element is None:
        return None
    mappings: dict[str, Any] = {}
    for field in (
        "exact_mappings",
        "close_mappings",
        "related_mappings",
        "broad_mappings",
        "narrow_mappings",
    ):
        value = getattr(element, field, None)
        if value:
            mappings[field] = list(value)
    return {
        "name": getattr(element, "name", None),
        "description": getattr(element, "description", None),
        "is_a": getattr(element, "is_a", None),
        "mixin": getattr(element, "mixin", None),
        "id_prefixes": list(getattr(element, "id_prefixes", None) or []),
        "mappings": mappings,
    }


def validate_identifier_resolution(component: dict[str, Any]) -> dict[str, Any]:
    """Check that an Athena concept was resolved to an ontology CURIE.

    Athena concept IDs are database identifiers, not Biolink biomedical CURIEs.
    The vocabulary-specific concept code must be used for interchange.
    """
    athena = component.get("athena_concept")
    biomedical_identifier = component.get("biomedical_identifier")
    if not athena:
        return {
            "status": "not_applicable",
            "biomedical_identifier": biomedical_identifier,
        }

    vocabulary_id = athena.get("vocabulary_id")
    expected_prefix = TRANSLATOR_PREFIX_BY_ATHENA_VOCABULARY.get(vocabulary_id)
    if expected_prefix is None:
        return {
            "status": "unsupported_athena_vocabulary",
            "athena_concept": athena,
            "biomedical_identifier": biomedical_identifier,
        }

    expected_identifier = f"{expected_prefix}:{athena.get('concept_code')}"
    return {
        "status": (
            "resolved" if biomedical_identifier == expected_identifier else "resolution_mismatch"
        ),
        "athena_concept": athena,
        "expected_biomedical_identifier": expected_identifier,
        "biomedical_identifier": biomedical_identifier,
    }


def inspect_element(toolkit: Toolkit, identifier: str) -> dict[str, Any]:
    try:
        element = toolkit.get_element(identifier)
        if element is None:
            return {"identifier": identifier, "exists": False}
        return {
            "identifier": identifier,
            "exists": True,
            "element": normalize_element(element),
            "ancestors": toolkit.get_ancestors(identifier, formatted=True),
        }
    except Exception as exc:  # retained as experiment evidence
        return {
            "identifier": identifier,
            "exists": False,
            "status": "execution_error",
            "error": f"{type(exc).__name__}: {exc}",
        }


def inspect_component(toolkit: Toolkit, component: dict[str, Any]) -> dict[str, Any]:
    candidates = component.get("candidate_categories", [])
    result = {
        "component_id": component["component_id"],
        "label": component["label"],
        "local_identifier": component.get("local_identifier"),
        "identifier_resolution": validate_identifier_resolution(component),
        "declared_mapping_status": component.get("mapping_status"),
        "candidate_categories": [],
    }
    if not candidates:
        result["evaluation_status"] = "not_proposed"
        return result

    result["candidate_categories"] = [
        inspect_element(toolkit, candidate) for candidate in candidates
    ]

    biomedical_identifier = component.get("biomedical_identifier")
    identifier_prefix = (
        biomedical_identifier.split(":", 1)[0]
        if biomedical_identifier and ":" in biomedical_identifier
        else None
    )
    for candidate in result["candidate_categories"]:
        allowed_prefixes = (candidate.get("element") or {}).get("id_prefixes", [])
        candidate["identifier_prefix"] = identifier_prefix
        if not identifier_prefix:
            prefix_status = "not_applicable"
        elif not allowed_prefixes:
            prefix_status = "no_prefix_guidance"
        elif identifier_prefix in allowed_prefixes:
            prefix_status = "listed"
        else:
            prefix_status = "not_listed"
        candidate["category_prefix_status"] = prefix_status
    result["evaluation_status"] = (
        "candidates_found"
        if any(item.get("exists") for item in result["candidate_categories"])
        else "missing_element"
    )
    return result


def inspect_association(toolkit: Toolkit, hypothesis: dict[str, Any]) -> dict[str, Any]:
    subject = inspect_element(toolkit, hypothesis["subject_category"])
    predicate = inspect_element(toolkit, hypothesis["predicate"])
    obj = inspect_element(toolkit, hypothesis["object_category"])

    result = {
        **hypothesis,
        "elements": {"subject": subject, "predicate": predicate, "object": obj},
    }
    if not all(item.get("exists") for item in (subject, predicate, obj)):
        result["evaluation_status"] = "missing_element"
        result["schema_valid"] = False
        return result

    try:
        valid = toolkit.validate_edge(
            hypothesis["subject_category"],
            hypothesis["predicate"],
            hypothesis["object_category"],
        )
        result["schema_valid"] = bool(valid)
        result["evaluation_status"] = "schema_valid" if valid else "schema_invalid"
    except Exception as exc:  # retained as experiment evidence
        result["schema_valid"] = False
        result["evaluation_status"] = "execution_error"
        result["error"] = f"{type(exc).__name__}: {exc}"
    return result


def build_report(toolkit: Toolkit, input_data: dict[str, Any], schema: str | None) -> dict[str, Any]:
    try:
        bmt_version = importlib.metadata.version("bmt")
    except importlib.metadata.PackageNotFoundError:
        bmt_version = "unknown"

    try:
        model_version = toolkit.get_model_version()
    except Exception:
        model_version = "unknown"

    return {
        "experiment_id": input_data["experiment_id"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "tooling": {
            "bmt_version": bmt_version,
            "biolink_model_version": model_version,
            "schema_argument": schema or "BMT packaged/default schema",
        },
        "interpretation_warning": (
            "Schema validity tests interoperability constraints only; it does not establish "
            "clinical or semantic correctness."
        ),
        "variable": input_data["variable"],
        "component_evaluations": [
            inspect_component(toolkit, component)
            for component in input_data["semantic_components"]
        ],
        "association_evaluations": [
            inspect_association(toolkit, hypothesis)
            for hypothesis in input_data["association_hypotheses"]
        ],
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        help="Optional single fixture. By default all JSON fixtures in input/ are evaluated.",
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--schema",
        help="Optional path or URL to a specific biolink-model.yaml file.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    toolkit = Toolkit(args.schema) if args.schema else Toolkit()
    input_paths = [args.input] if args.input else sorted((EXPERIMENT_DIR / "input").glob("*.json"))
    reports = []
    for input_path in input_paths:
        input_data = json.loads(input_path.read_text(encoding="utf-8"))
        evaluated = build_report(toolkit, input_data, args.schema)
        evaluated["input_fixture"] = input_path.name
        reports.append(evaluated)
    report = {
        "experiment_id": "003",
        "fixture_count": len(reports),
        "reports": reports,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
