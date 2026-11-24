#!/usr/bin/env python3
"""Run explicit, narrow TRAPI lookup queries against ROBOKOP KG."""

from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


EXPERIMENT_DIR = Path(__file__).resolve().parent
DEFAULT_ENDPOINT = "https://robokop-automat.apps.renci.org/robokopkg/query"
DEFAULT_OUTPUT = EXPERIMENT_DIR / "output" / "trapi_query_results.json"


def build_request(query: dict[str, str]) -> dict[str, Any]:
    root_position = query.get("root_position", "subject")
    if root_position not in {"subject", "object"}:
        raise ValueError(f"Unsupported root_position: {root_position}")
    subject = "root" if root_position == "subject" else "candidate"
    obj = "candidate" if root_position == "subject" else "root"
    return {
        "message": {
            "query_graph": {
                "nodes": {
                    "root": {
                        "ids": [query["root_id"]],
                        "categories": [query["root_category"]],
                    },
                    "candidate": {"categories": [query["target_category"]]},
                },
                "edges": {
                    "relationship": {
                        "subject": subject,
                        "object": obj,
                        "predicates": [query["predicate"]],
                    }
                },
            }
        },
        "workflow": [{"id": "lookup"}],
    }


def post_query(endpoint: str, payload: dict[str, Any], timeout: int) -> tuple[Any, dict[str, Any]]:
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Accept": "application/json", "Content-Type": "application/json"},
        method="POST",
    )
    started = time.monotonic()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.load(response), {
                "status": "success",
                "http_status": response.status,
                "elapsed_seconds": round(time.monotonic() - started, 3),
            }
    except urllib.error.HTTPError as exc:
        return None, {
            "status": "http_error",
            "http_status": exc.code,
            "error": exc.read().decode("utf-8", errors="replace")[:4000],
            "elapsed_seconds": round(time.monotonic() - started, 3),
        }
    except Exception as exc:
        return None, {
            "status": "request_error",
            "error": f"{type(exc).__name__}: {exc}",
            "elapsed_seconds": round(time.monotonic() - started, 3),
        }


def response_summary(response: Any) -> dict[str, Any]:
    if not response:
        return {"result_count": 0, "node_count": 0, "edge_count": 0}
    message = response.get("message") or {}
    graph = message.get("knowledge_graph") or {}
    return {
        "result_count": len(message.get("results") or []),
        "node_count": len(graph.get("nodes") or {}),
        "edge_count": len(graph.get("edges") or {}),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", default=DEFAULT_ENDPOINT)
    parser.add_argument("--plan", type=Path, default=EXPERIMENT_DIR / "trapi_query_plan.json")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--query-id")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    queries = json.loads(args.plan.read_text(encoding="utf-8"))
    if args.query_id:
        queries = [query for query in queries if query["query_id"] == args.query_id]
        if not queries:
            raise SystemExit(f"Unknown query id: {args.query_id}")

    results = []
    for query in queries:
        payload = build_request(query)
        response, request_status = post_query(args.endpoint, payload, args.timeout)
        results.append(
            {
                "query": query,
                "request": payload,
                "request_status": request_status,
                "summary": response_summary(response),
                "response": response,
            }
        )

    report = {
        "experiment_id": "004-trapi",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "endpoint": args.endpoint,
        "query_count": len(results),
        "results": results,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
