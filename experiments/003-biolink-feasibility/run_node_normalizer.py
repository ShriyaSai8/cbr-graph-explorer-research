#!/usr/bin/env python3
"""Normalize ontology CURIEs from all Experiment 003 fixtures using Translator NodeNorm."""

from __future__ import annotations

import argparse
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


EXPERIMENT_DIR = Path(__file__).resolve().parent
DEFAULT_ENDPOINT = "https://nodenormalization-sri.renci.org/1.5/get_normalized_nodes"
DEFAULT_OUTPUT = EXPERIMENT_DIR / "output" / "node_normalizer_report.json"


def collect_identifiers(input_dir: Path) -> tuple[list[str], dict[str, list[dict[str, str]]]]:
    provenance: dict[str, list[dict[str, str]]] = {}
    for path in sorted(input_dir.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for component in data.get("semantic_components", []):
            identifier = component.get("biomedical_identifier")
            if not identifier:
                continue
            provenance.setdefault(identifier, []).append(
                {
                    "fixture": path.name,
                    "component_id": component["component_id"],
                    "label": component["label"],
                }
            )
    return sorted(provenance), provenance


def request_normalization(endpoint: str, identifiers: list[str]) -> dict[str, Any]:
    payload = json.dumps(
        {
            "curies": identifiers,
            "conflate": False,
            "drug_chemical_conflate": False,
            "description": True,
            "individual_types": True,
            "include_taxa": True,
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        endpoint,
        data=payload,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def summarize(
    identifiers: list[str], provenance: dict[str, list[dict[str, str]]], results: dict[str, Any]
) -> list[dict[str, Any]]:
    summary = []
    for identifier in identifiers:
        normalized = results.get(identifier)
        summary.append(
            {
                "input_identifier": identifier,
                "source_components": provenance[identifier],
                "normalization_status": "normalized" if normalized else "not_normalized",
                "preferred_identifier": (
                    (normalized.get("id") or {}).get("identifier") if normalized else None
                ),
                "preferred_label": ((normalized.get("id") or {}).get("label") if normalized else None),
                "biolink_types": normalized.get("type", []) if normalized else [],
                "equivalent_identifier_count": (
                    len(normalized.get("equivalent_identifiers", [])) if normalized else 0
                ),
            }
        )
    return summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", default=DEFAULT_ENDPOINT)
    parser.add_argument("--input-dir", type=Path, default=EXPERIMENT_DIR / "input")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    identifiers, provenance = collect_identifiers(args.input_dir)
    raw_results = request_normalization(args.endpoint, identifiers)
    report = {
        "experiment_id": "003-node-normalizer",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "endpoint": args.endpoint,
        "identifier_count": len(identifiers),
        "summary": summarize(identifiers, provenance, raw_results),
        "raw_results": raw_results,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
