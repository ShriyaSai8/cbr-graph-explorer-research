#!/usr/bin/env python3
"""Run the existing literature LangGraph on the three frozen Experiment 005 cases."""

from __future__ import annotations

import json
import os
import pathlib
import sys
import time
import argparse


ROOT = pathlib.Path(__file__).resolve().parents[1]
AGENT_ROOT = ROOT / "source_snapshot"
sys.path.insert(0, str(AGENT_ROOT))

from src.research_agent_graph import build_graph  # noqa: E402


DOMAIN_ID = "cardiometabolic_health"
CASES = ["subgroup:bbc:1", "subgroup:clinical:3", "subgroup:clinical:12"]
CATALOGUE_DIR = pathlib.Path(os.environ.get("CBR_CATALOGUE_DIR", "catalog"))
OUTPUT = ROOT / "output" / "live_agent_results.json"
STATUS = ROOT / "output" / "agent_run_status.json"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("subgroups", nargs="*", default=CASES)
    parser.add_argument("--output", type=pathlib.Path, default=OUTPUT)
    args = parser.parse_args()
    graph = build_graph()
    results = []
    failures = []
    started = time.time()
    for subgroup_id in args.subgroups:
        print(f"RUNNING {subgroup_id}", flush=True)
        try:
            state = graph.invoke({
                "subgroup_id": subgroup_id,
                "domain_id": DOMAIN_ID,
                "catalogue_dir": str(CATALOGUE_DIR),
            })
            artifact = state["research_evidence_artifact"]
            results.append({"subgroup_id": subgroup_id, "artifact": artifact})
            print(
                f"COMPLETED {subgroup_id}: {artifact.get('status')} "
                f"support={len(artifact.get('supporting_evidence', []))}",
                flush=True,
            )
        except Exception as exc:
            failures.append(
                {"subgroup_id": subgroup_id, "error_type": type(exc).__name__, "error": str(exc)}
            )
            print(f"FAILED {subgroup_id}: {type(exc).__name__}: {exc}", flush=True)

    payload = {
        "experiment": "005-literature-proposal-route",
        "domain_id": DOMAIN_ID,
        "model": "qwen3.8:27b",
        "cases": results,
        "failures": failures,
        "elapsed_seconds": round(time.time() - started, 2),
        "membership_decision_made": False,
    }
    args.output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    status = {
        "phase": "B_agent_comparison",
        "status": "completed" if not failures else "completed_with_failures",
        "checked_at": "2026-11-24",
        "endpoint": "private_llm_endpoint",
        "model": "qwen3.8:27b",
        "completed_cases": len(results),
        "failed_cases": len(failures),
        "result_file": str(args.output),
    }
    STATUS.write_text(json.dumps(status, indent=2) + "\n")
    print(json.dumps(status, indent=2))
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
