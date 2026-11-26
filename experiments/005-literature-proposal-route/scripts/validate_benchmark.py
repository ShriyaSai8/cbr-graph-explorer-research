#!/usr/bin/env python3
"""Deterministically validate Experiment 005 evidence provenance and scope fields."""

from __future__ import annotations

import json
import pathlib


ROOT = pathlib.Path(__file__).resolve().parents[1]
BENCHMARK = ROOT / "benchmark" / "evidence.json"
PUBMED = ROOT / "output" / "pubmed_records.json"
REPORT = ROOT / "output" / "validation_report.json"
REQUIRED = {
    "case_id", "pmid", "source_type", "population", "region", "relationship",
    "polarity", "scope", "supported_variables", "exact_passage", "judgement", "caveats",
}


def normalize(value: str) -> str:
    return " ".join(value.split()).replace("−", "-")


def main() -> None:
    benchmark = json.loads(BENCHMARK.read_text())
    pubmed = json.loads(PUBMED.read_text())["records"]
    checks = []
    failures = []
    for index, row in enumerate(benchmark["records"]):
        missing = sorted(REQUIRED - set(row))
        record = pubmed.get(row.get("pmid", ""))
        passage = normalize(row.get("exact_passage", ""))
        exact_match = bool(record) and passage in normalize(record["abstract"])
        context = row.get("context_passage")
        context_match = context is None or (
            bool(record) and normalize(context) in normalize(record["abstract"])
        )
        supported_nonempty = bool(row.get("supported_variables"))
        caveats_nonempty = bool(row.get("caveats"))
        check = {
            "index": index,
            "case_id": row.get("case_id"),
            "pmid": row.get("pmid"),
            "missing_required_fields": missing,
            "pubmed_record_found": bool(record),
            "exact_passage_found": exact_match,
            "context_passage_found": context_match,
            "supported_variables_nonempty": supported_nonempty,
            "caveats_nonempty": caveats_nonempty,
        }
        check["passed"] = all(
            [not missing, bool(record), exact_match, context_match, supported_nonempty, caveats_nonempty]
        )
        checks.append(check)
        if not check["passed"]:
            failures.append(check)

    report = {
        "benchmark_records": len(checks),
        "passed": len(checks) - len(failures),
        "failed": len(failures),
        "all_passed": not failures,
        "checks": checks,
    }
    REPORT.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key: report[key] for key in ["benchmark_records", "passed", "failed", "all_passed"]}, indent=2))
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
