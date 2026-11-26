"""Domain-neutral PubMed retrieval and deterministically validated LLM extraction."""

from __future__ import annotations

import json
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from .proposal_agent import DEFAULT_ENDPOINT, DEFAULT_MODEL


PROJECT_ROOT = Path(__file__).resolve().parents[1]
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
EUROPE_PMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"

SYSTEM_PROMPT = """You screen PubMed records for the CBR Graph Explorer.
The task is domain-neutral: do not assume neurodegeneration, ageing, dementia, or a research hypothesis unless supplied.
Use only the supplied titles and abstracts. Never invent a PMID, variable, result, or passage.
DIRECT means the paper explicitly studies a supplied CBR measure/construct in relation to the domain.
INDIRECT means the evidence supports a clinically meaningful intermediate relationship.
CONTEXTUAL means it supports a risk, protective, behavioural, or population context but not direct measurement.
NOT_RELEVANT means the record does not support the subgroup-domain relationship.
Set claim_polarity to SUPPORTS_RELATIONSHIP only when the reported finding supports the relationship.
Use DOES_NOT_SUPPORT for null or contradictory findings, MIXED for explicitly mixed findings, and NOT_APPLICABLE only for NOT_RELEVANT records.
For DIRECT, INDIRECT, or CONTEXTUAL, copy at least one exact contiguous passage from the supplied title or abstract.
Return exactly one JSON object and no markdown."""


def _config() -> dict[str, Any]:
    return json.loads((PROJECT_ROOT / "config" / "research_agent.json").read_text())


def _schema() -> dict[str, Any]:
    return json.loads((PROJECT_ROOT / "schemas" / "research_evidence.schema.json").read_text())


def _clean_term(value: str) -> str:
    value = re.sub(r"[^A-Za-z0-9%+\- /]", " ", value or "")
    return re.sub(r"\s+", " ", value).strip()


def _variable_search_term(variable: dict[str, Any]) -> str:
    """Prefer the human description and remove recurring codebook boilerplate."""
    description = variable.get("variable_description", "") or ""
    match = re.match(
        r"Clinician-(?:measured|calculated|recorded) (.+?)(?: of the individual)?, assessed during .+$",
        description,
        flags=re.IGNORECASE,
    )
    if match:
        return _clean_term(match.group(1))
    name = re.sub(r"^(?:body_measurements?\d*|phy_neu_exam_\d+)_", "", variable.get("variable_name", ""), flags=re.IGNORECASE)
    name = re.sub(r"_\d+$", "", name).replace("_", " ")
    return _clean_term(name)


def build_research_question(subgroup: dict[str, Any], domain: dict[str, Any]) -> str:
    return (
        f"Does published literature support a clinically meaningful relationship between "
        f"the CBR subgroup '{subgroup['subgroup_label']}' and the predefined domain "
        f"'{domain['label']}', and is that relationship direct, indirect, or contextual?"
    )


def build_pubmed_queries(
    subgroup: dict[str, Any], variables: list[dict[str, Any]], domain: dict[str, Any]
) -> list[str]:
    """Build auditable broad-to-specific searches without an LLM or hidden hypothesis."""
    subgroup_term = _clean_term(subgroup["subgroup_label"])
    domain_term = _clean_term(domain["label"].replace("&", "and"))
    variable_terms = []
    for variable in variables:
        name = _variable_search_term(variable)
        if name and name.lower() not in {x.lower() for x in variable_terms}:
            variable_terms.append(name)
    variable_terms = variable_terms[:12]
    measure_block = " OR ".join(f'"{term}"[Title/Abstract]' for term in variable_terms)
    controlled_terms = _config().get("domain_search_terms", {}).get(domain["id"], [domain_term])
    domain_block = " OR ".join(f'"{_clean_term(term)}"[Title/Abstract]' for term in controlled_terms)
    queries = [f'"{subgroup_term}"[Title/Abstract] AND ({domain_block})']
    if measure_block:
        queries.append(f"({measure_block}) AND ({domain_block})")
    # A broad, auditable fallback catches papers using domain terminology but not the CBR subgroup label.
    queries.append(f"({measure_block}) AND ({domain_block})" if measure_block else f'"{domain_term}"[Title/Abstract]')
    return list(dict.fromkeys(queries))[: _config()["maximum_queries"]]


def _request_json(url: str, params: dict[str, Any]) -> dict[str, Any]:
    full_url = f"{url}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(full_url, headers={"User-Agent": "CBR-Graph-Explorer/0.1"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def search_pubmed(queries: list[str]) -> tuple[list[str], list[dict[str, Any]]]:
    pmids: list[str] = []
    audit = []
    for query in queries:
        payload = _request_json(
            f"{EUTILS}/esearch.fcgi",
            {"db": "pubmed", "term": query, "retmode": "json", "retmax": _config()["retmax_per_query"], "sort": "relevance"},
        )
        ids = payload.get("esearchresult", {}).get("idlist", [])
        audit.append({"query": query, "returned_pmids": ids})
        pmids.extend(ids)
    return list(dict.fromkeys(pmids))[: _config()["maximum_articles_for_llm"]], audit


def _text(element: ET.Element | None) -> str:
    return "" if element is None else "".join(element.itertext()).strip()


def fetch_pubmed_records(pmids: list[str]) -> list[dict[str, Any]]:
    if not pmids:
        return []
    params = urllib.parse.urlencode({"db": "pubmed", "id": ",".join(pmids), "retmode": "xml"})
    request = urllib.request.Request(
        f"{EUTILS}/efetch.fcgi?{params}", headers={"User-Agent": "CBR-Graph-Explorer/0.1"}
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        root = ET.parse(response).getroot()
    records = []
    for article in root.findall(".//PubmedArticle"):
        citation = article.find("MedlineCitation")
        if citation is None:
            continue
        pmid = _text(citation.find("PMID"))
        body = citation.find("Article")
        if body is None:
            continue
        abstract_parts = []
        for part in body.findall(".//Abstract/AbstractText"):
            label = part.attrib.get("Label")
            text = _text(part)
            abstract_parts.append(f"{label}: {text}" if label else text)
        pub_types = [_text(item) for item in body.findall(".//PublicationTypeList/PublicationType")]
        records.append(
            {
                "record_id": f"PMID:{pmid}",
                "source_databases": ["PubMed"],
                "pmid": pmid,
                "pmcid": None,
                "doi": None,
                "title": _text(body.find("ArticleTitle")),
                "abstract": "\n".join(x for x in abstract_parts if x),
                "journal": _text(body.find("Journal/Title")),
                "publication_types": pub_types,
                "pubmed_url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                "is_preprint": False,
            }
        )
    return records


def _europe_pmc_query(pubmed_query: str) -> str:
    return re.sub(r'"([^"]+)"\[Title/Abstract\]', r'TITLE_ABS:"\1"', pubmed_query)


def search_europe_pmc(queries: list[str]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    records, audit = [], []
    for original in queries:
        query = _europe_pmc_query(original)
        payload = _request_json(EUROPE_PMC, {
            "query": query, "format": "json", "resultType": "core",
            "pageSize": _config()["europe_pmc_retmax_per_query"],
        })
        results = payload.get("resultList", {}).get("result", [])
        audit.append({"source": "Europe PMC", "query": query, "returned_count": len(results)})
        for item in results:
            pmid, pmcid, doi = item.get("pmid"), item.get("pmcid"), item.get("doi")
            source, ext_id = item.get("source", "UNKNOWN"), str(item.get("id") or item.get("extId") or "")
            record_id = f"PMID:{pmid}" if pmid else f"PMCID:{pmcid}" if pmcid else f"DOI:{doi}" if doi else f"EPMC:{source}:{ext_id}"
            pub_types = item.get("pubTypeList", {}).get("pubType", [])
            records.append({
                "record_id": record_id, "source_databases": ["Europe PMC"],
                "pmid": pmid, "pmcid": pmcid, "doi": doi,
                "title": item.get("title", ""), "abstract": item.get("abstractText", ""),
                "journal": item.get("journalTitle", ""), "publication_types": pub_types,
                "pubmed_url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else None,
                "europe_pmc_url": f"https://europepmc.org/article/{source}/{ext_id}",
                "is_preprint": any("preprint" in str(x).lower() for x in pub_types) or source == "PPR",
            })
    return records, audit


def merge_literature_records(*record_groups: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    for record in (item for group in record_groups for item in group):
        key = record["record_id"]
        if key not in merged:
            merged[key] = record
            continue
        current = merged[key]
        current["source_databases"] = sorted(set(current["source_databases"] + record["source_databases"]))
        for field in ("pmid", "pmcid", "doi", "title", "abstract", "journal", "pubmed_url", "europe_pmc_url"):
            if not current.get(field) and record.get(field): current[field] = record[field]
        current["publication_types"] = sorted(set(current.get("publication_types", []) + record.get("publication_types", [])))
        current["is_preprint"] = current.get("is_preprint", False) or record.get("is_preprint", False)
    return list(merged.values())


def build_screening_context(
    subgroup: dict[str, Any], variables: list[dict[str, Any]], domain: dict[str, Any], records: list[dict[str, Any]]
) -> dict[str, Any]:
    return {
        "question": build_research_question(subgroup, domain),
        "subgroup": subgroup,
        "domain": {key: domain[key] for key in ("id", "label", "definition", "includes", "excludes")},
        "variables": [
            {
                "variable_id": item["variable_id"],
                "name": item["variable_name"],
                "description": item.get("variable_description", ""),
            }
            for item in variables
        ],
        "pubmed_records": [record for record in records if record.get("abstract", "").strip()],
        "output_schema": _schema(),
    }


def call_research_llm(
    context: dict[str, Any], prior_output: dict[str, Any] | None = None, validation_errors: list[str] | None = None
) -> tuple[dict[str, Any], dict[str, Any]]:
    instruction: dict[str, Any] = {"screening_context": context}
    if prior_output is not None:
        instruction = {
            "instruction": "Repair only the listed validation failures using the same supplied records.",
            "validation_errors": validation_errors or [],
            "prior_output": prior_output,
            "screening_context": context,
        }
    payload = {
        "model": DEFAULT_MODEL,
        "temperature": 0,
        # This node performs constrained extraction, not open-ended reasoning.
        # Disabling extended thinking prevents the model from consuming the
        # completion budget before emitting the required JSON object.
        "think": False,
        "max_tokens": 10000,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps(instruction, ensure_ascii=False)},
        ],
    }
    request = urllib.request.Request(
        DEFAULT_ENDPOINT, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}
    )
    started = time.perf_counter()
    with urllib.request.urlopen(request, timeout=900) as response:
        raw = json.load(response)
    content = raw["choices"][0]["message"]["content"].strip()
    if not content:
        raise ValueError("Qwen returned an empty content field; no JSON artifact was produced")
    return json.loads(content), {
        "model": DEFAULT_MODEL,
        "endpoint": DEFAULT_ENDPOINT,
        "latency_seconds": round(time.perf_counter() - started, 3),
        "usage": raw.get("usage", {}),
        "raw_content": content,
    }


def validate_research_output(output: dict[str, Any], context: dict[str, Any]) -> list[str]:
    errors = [error.message for error in Draft202012Validator(_schema()).iter_errors(output)]
    if output.get("subgroup_id") != context["subgroup"]["subgroup_id"]:
        errors.append("subgroup_id does not match the supplied subgroup")
    if output.get("domain_id") != context["domain"]["id"]:
        errors.append("domain_id does not match the supplied domain")
    if output.get("question") != context["question"]:
        errors.append("question does not match the deterministic research question")

    records = {record["record_id"]: record for record in context["pubmed_records"]}
    variable_ids = {item["variable_id"] for item in context["variables"]}
    seen_pmids = set()
    for assessment in output.get("article_assessments", []):
        pmid = assessment.get("record_id")
        if pmid in seen_pmids: errors.append(f"duplicate record assessment: {pmid}")
        seen_pmids.add(pmid); record = records.get(pmid)
        if record is None:
            errors.append(f"record was not supplied by retrieval: {pmid}")
            continue
        unknown = set(assessment.get("supported_variable_ids", [])) - variable_ids
        if unknown:
            errors.append(f"PMID {pmid} uses unknown variable IDs: {sorted(unknown)}")
        relevance = assessment.get("relevance")
        polarity = assessment.get("claim_polarity")
        passages = assessment.get("supporting_passages", [])
        if relevance == "NOT_RELEVANT":
            if polarity != "NOT_APPLICABLE":
                errors.append(f"NOT_RELEVANT PMID {pmid} must use NOT_APPLICABLE polarity")
            if assessment.get("supported_variable_ids") or passages:
                errors.append(f"NOT_RELEVANT PMID {pmid} must not claim variables or passages")
        else:
            if polarity == "NOT_APPLICABLE":
                errors.append(f"relevant PMID {pmid} cannot use NOT_APPLICABLE polarity")
            if not passages:
                errors.append(f"assessed PMID {pmid} requires an exact supporting passage")
        haystack = f"{record['title']}\n{record['abstract']}"
        for passage in passages:
            if passage not in haystack:
                errors.append(f"PMID {pmid} passage is not an exact substring of the supplied record: {passage!r}")
    missing = set(records) - seen_pmids
    if missing:
        errors.append(f"missing assessments for supplied PMIDs: {sorted(missing)}")
    return sorted(set(errors))


def make_evidence_artifact(
    output: dict[str, Any], context: dict[str, Any], queries: list[str], search_audit: list[dict[str, Any]],
    model_audit: list[dict[str, Any]], validation_errors: list[str]
) -> dict[str, Any]:
    records = {record["record_id"]: record for record in context["pubmed_records"]}
    supporting_evidence = []
    counterevidence = []
    mixed_evidence = []
    for assessment in output.get("article_assessments", []):
        if assessment.get("relevance") == "NOT_RELEVANT":
            continue
        pmid = assessment["record_id"]
        item = {
            "evidence_ref": f"RESEARCH_RECORD:{pmid}",
            **assessment,
            "citation": records.get(pmid, {}),
            "validation_status": "VALID" if not validation_errors else "INVALID",
        }
        if assessment.get("claim_polarity") == "SUPPORTS_RELATIONSHIP":
            supporting_evidence.append(item)
        elif assessment.get("claim_polarity") == "DOES_NOT_SUPPORT":
            counterevidence.append(item)
        else:
            mixed_evidence.append(item)
    return {
        "schema_version": "0.1.0",
        "status": "VALIDATED" if not validation_errors else "VALIDATION_FAILED",
        "subgroup_id": context["subgroup"]["subgroup_id"],
        "domain_id": context["domain"]["id"],
        "question": context["question"],
        "queries": queries,
        "search_audit": search_audit,
        "retrieved_records": context["pubmed_records"],
        "supporting_evidence": supporting_evidence,
        "counterevidence": counterevidence,
        "mixed_evidence": mixed_evidence,
        "validation_errors": validation_errors,
        "model_audit": model_audit,
        "limitations": [
            "Beta searches PubMed titles and abstracts only; absence of evidence is not evidence of no relationship.",
            "Retrieval relevance and publication quality are not yet combined into an evidence-quality score.",
            "Every accepted relationship remains a proposal requiring clinician review.",
        ],
    }
