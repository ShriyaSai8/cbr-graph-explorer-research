#!/usr/bin/env python3
"""Compare completed live-agent artifacts with the frozen Experiment 005 benchmark."""

from __future__ import annotations

import collections
import json
import pathlib


ROOT = pathlib.Path(__file__).resolve().parents[1]
BENCHMARK = ROOT / "benchmark" / "evidence.json"
RUN_FILES = [ROOT / "output" / "live_agent_results.json", ROOT / "output" / "gpaq_final_retry.json"]
OUTPUT = ROOT / "output" / "evaluation.json"


def main() -> None:
    benchmark = json.loads(BENCHMARK.read_text())
    expected_by_case: dict[str, set[str]] = collections.defaultdict(set)
    for row in benchmark["records"]:
        expected_by_case[row["case_id"]].add(row["pmid"])
    cases = []
    for path in RUN_FILES:
        cases.extend(json.loads(path.read_text())["cases"])

    evaluations = []
    all_expected: set[str] = set()
    all_retrieved: set[str] = set()
    for case in cases:
        subgroup_id = case["subgroup_id"]
        artifact = case["artifact"]
        expected = expected_by_case[subgroup_id]
        retrieved = {str(record["pmid"]) for record in artifact["retrieved_records"] if record.get("pmid")}
        matched = expected & retrieved
        all_expected |= expected
        all_retrieved |= retrieved
        support = artifact["supporting_evidence"]
        evaluations.append({
            "subgroup_id": subgroup_id,
            "status": artifact["status"],
            "retrieved_record_count": len(artifact["retrieved_records"]),
            "supporting_record_count": len(support),
            "counterevidence_record_count": len(artifact["counterevidence"]),
            "mixed_record_count": len(artifact["mixed_evidence"]),
            "direct_support_count": sum(row["relevance"] == "DIRECT" for row in support),
            "indirect_support_count": sum(row["relevance"] == "INDIRECT" for row in support),
            "contextual_support_count": sum(row["relevance"] == "CONTEXTUAL" for row in support),
            "preprint_support_count": sum(bool(row["citation"].get("is_preprint")) for row in support),
            "model_attempt_count": len(artifact["model_audit"]),
            "required_exact_passage_repair": len(artifact["model_audit"]) > 1,
            "benchmark_pmids": sorted(expected),
            "retrieved_benchmark_pmids": sorted(matched),
            "benchmark_retrieval_recall": round(len(matched) / len(expected), 4) if expected else None,
        })

    output = {
        "experiment": "005-literature-proposal-route",
        "case_count": len(evaluations),
        "total_retrieved_records": sum(row["retrieved_record_count"] for row in evaluations),
        "total_supporting_records": sum(row["supporting_record_count"] for row in evaluations),
        "total_counterevidence_records": sum(row["counterevidence_record_count"] for row in evaluations),
        "total_mixed_records": sum(row["mixed_record_count"] for row in evaluations),
        "benchmark_paper_count": len(all_expected),
        "retrieved_benchmark_paper_count": len(all_expected & all_retrieved),
        "benchmark_retrieval_recall": round(len(all_expected & all_retrieved) / len(all_expected), 4),
        "cases": evaluations,
        "membership_decision_made": False,
    }
    OUTPUT.write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
