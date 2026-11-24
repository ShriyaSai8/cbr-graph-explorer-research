#!/usr/bin/env python3
"""Run bounded, provenance-preserving neighbourhood queries against ROBOKOP KG."""

from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


EXPERIMENT_DIR = Path(__file__).resolve().parent
DEFAULT_BASE_URL = "https://robokop-automat.apps.renci.org/robokopkg"
DEFAULT_OUTPUT = EXPERIMENT_DIR / "output" / "robokop_neighbourhoods.json"
DISCOVERY_LABELS = [
    "biolink:PhenotypicFeature",
    "biolink:Disease",
    "biolink:BehavioralFeature",
    "biolink:ClinicalAttribute",
    "biolink:Procedure",
]


def request_json(
    url: str,
    *,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    timeout: int = 60,
) -> tuple[dict[str, Any] | list[Any] | None, dict[str, Any]]:
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Accept": "application/json", "Content-Type": "application/json"},
        method=method,
    )
    started = time.monotonic()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            result = json.load(response)
            return result, {
                "status": "success",
                "http_status": response.status,
                "elapsed_seconds": round(time.monotonic() - started, 3),
            }
    except urllib.error.HTTPError as exc:
        return None, {
            "status": "http_error",
            "http_status": exc.code,
            "error": exc.read().decode("utf-8", errors="replace")[:2000],
            "elapsed_seconds": round(time.monotonic() - started, 3),
        }
    except Exception as exc:
        return None, {
            "status": "request_error",
            "error": f"{type(exc).__name__}: {exc}",
            "elapsed_seconds": round(time.monotonic() - started, 3),
        }


def cypher_query(identifier: str, limit: int, labels: list[str] | None = None) -> str:
    safe_identifier = identifier.replace("'", "\\'")
    where_clause = ""
    if labels:
        quoted_labels = ", ".join(f"'{label}'" for label in labels)
        where_clause = (
            f"WHERE any(candidate_label IN labels(adjacent) "
            f"WHERE candidate_label IN [{quoted_labels}]) "
        )
    return (
        f"MATCH (root {{id: '{safe_identifier}'}})-[edge]-(adjacent) "
        f"{where_clause}"
        "RETURN root.id AS root_id, root.name AS root_name, "
        "edge.id AS edge_id, type(edge) AS predicate, properties(edge) AS edge_properties, "
        "adjacent.id AS adjacent_id, adjacent.name AS adjacent_name, "
        "labels(adjacent) AS adjacent_labels, properties(adjacent) AS adjacent_properties "
        f"LIMIT {limit}"
    )


def schema_summary_query(identifier: str, limit: int = 100) -> str:
    safe_identifier = identifier.replace("'", "\\'")
    return (
        f"MATCH (root {{id: '{safe_identifier}'}})-[edge]-(adjacent) "
        "RETURN type(edge) AS predicate, labels(adjacent) AS adjacent_labels, "
        "count(*) AS edge_count "
        "ORDER BY edge_count DESC "
        f"LIMIT {limit}"
    )


def evaluate_root(base_url: str, root: dict[str, Any], limit: int, timeout: int) -> dict[str, Any]:
    encoded_identifier = urllib.parse.quote(root["identifier"], safe="")
    node, node_request = request_json(
        f"{base_url}/node/{encoded_identifier}", timeout=timeout
    )
    schema_summary, schema_summary_request = request_json(
        f"{base_url}/cypher",
        method="POST",
        payload={"query": schema_summary_query(root["identifier"])},
        timeout=timeout,
    )
    discovery_neighbourhood, discovery_request = request_json(
        f"{base_url}/cypher",
        method="POST",
        payload={"query": cypher_query(root["identifier"], limit, DISCOVERY_LABELS)},
        timeout=timeout,
    )
    return {
        **root,
        "node_request": node_request,
        "node": node,
        "schema_summary_request": schema_summary_request,
        "schema_summary": schema_summary,
        "discovery_request": discovery_request,
        "discovery_neighbourhood": discovery_neighbourhood,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--roots", type=Path, default=EXPERIMENT_DIR / "query_roots.json")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--query-id", help="Run only one configured query root.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    roots = json.loads(args.roots.read_text(encoding="utf-8"))
    if args.query_id:
        roots = [root for root in roots if root["query_id"] == args.query_id]
        if not roots:
            raise SystemExit(f"Unknown query id: {args.query_id}")

    results = [
        evaluate_root(args.base_url, root, args.limit, args.timeout) for root in roots
    ]
    report = {
        "experiment_id": "004",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "base_url": args.base_url,
        "limit_per_root": args.limit,
        "timeout_seconds": args.timeout,
        "root_count": len(results),
        "results": results,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
