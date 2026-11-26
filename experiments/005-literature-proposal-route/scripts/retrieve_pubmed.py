#!/usr/bin/env python3
"""Retrieve frozen Experiment 005 PubMed records from NCBI E-utilities."""

from __future__ import annotations

import json
import pathlib
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET


ROOT = pathlib.Path(__file__).resolve().parents[1]
BENCHMARK = ROOT / "benchmark" / "evidence.json"
OUTPUT = ROOT / "output" / "pubmed_records.json"


def text_content(node: ET.Element | None) -> str:
    return "" if node is None else "".join(node.itertext()).strip()


def main() -> None:
    benchmark = json.loads(BENCHMARK.read_text())
    pmids = sorted({row["pmid"] for row in benchmark["records"]}, key=int)
    params = urllib.parse.urlencode(
        {"db": "pubmed", "id": ",".join(pmids), "retmode": "xml"}
    )
    url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?{params}"
    with urllib.request.urlopen(url, timeout=60) as response:
        xml_bytes = response.read()

    root = ET.fromstring(xml_bytes)
    records: dict[str, dict[str, object]] = {}
    for article in root.findall(".//PubmedArticle"):
        pmid = text_content(article.find(".//PMID"))
        abstract = " ".join(
            text_content(section)
            for section in article.findall(".//Abstract/AbstractText")
        )
        publication_types = [
            text_content(node)
            for node in article.findall(".//PublicationType")
            if text_content(node)
        ]
        records[pmid] = {
            "pmid": pmid,
            "title": text_content(article.find(".//ArticleTitle")),
            "abstract": abstract,
            "publication_types": publication_types,
            "source_url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
            "retrieval_url": url,
        }

    missing = sorted(set(pmids) - set(records))
    if missing:
        raise SystemExit(f"PubMed did not return: {missing}")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps({"records": records}, indent=2, ensure_ascii=False) + "\n")
    print(f"wrote {OUTPUT}: {len(records)} records")


if __name__ == "__main__":
    main()
