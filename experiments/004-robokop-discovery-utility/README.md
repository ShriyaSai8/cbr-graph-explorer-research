# Experiment 004: ROBOKOP Discovery Utility

## Research question

Does a Biolink-mediated ROBOKOP query provide relevant, explainable and provenance-supported discovery relationships that justify maintaining a CBR-to-Biolink adapter?

## Knowledge base

The primary knowledge base is the integrated ROBOKOP KG served by the ROBOKOP Automat API. ROBOKOP is treated as an aggregator. Every returned relationship must retain its underlying primary knowledge source and supporting publications when those fields are available.

## Query concepts

Positive roots are the three Experiment 003 concepts successfully normalized by Translator Node Normalizer:

- `EFO:0006335` — systolic blood pressure;
- `EFO:0004340` — body mass index;
- `MONDO:0005015` — diabetes mellitus.

Negative controls are three real CBR concepts that did not normalize through the tested Node Normalizer endpoint:

- `SNOMEDCT:3531000237106` — HbA1c percent in blood;
- `SNOMEDCT:68130003` — physical activity;
- `SNOMEDCT:46977006` — language comprehension.

## Staged retrieval

1. Verify whether each identifier exists as a ROBOKOP node.
2. Retrieve a bounded one-hop neighbourhood using the ROBOKOP Cypher endpoint.
3. Preserve node categories, Biolink predicates, edge properties, primary sources and publications.
4. Use the observed schema to construct equivalent standard TRAPI lookup queries.
5. Compare returned concepts with CBR-mapped concepts and the direct SNOMED baseline.

The bounded Cypher stage is a diagnostic retrieval step. It prevents unrestricted one-hop requests from producing unbounded responses or hanging. The final interoperability assessment must also exercise the TRAPI `/query` endpoint.

## Run

From the repository root:

```bash
.venv/bin/python experiments/004-robokop-discovery-utility/run_robokop.py
```

Raw live-service output is written under `output/` and is Gitignored. Reviewed summaries and conclusions belong in this page.

Narrow standard TRAPI queries are run with:

```bash
.venv/bin/python experiments/004-robokop-discovery-utility/run_trapi.py
```

The explicit query plan tests correlated phenotype/disease relationships and diabetes phenotypes before any broad `related_to` expansion.

The direct Athena baseline and compact review tables are generated with:

```bash
.venv/bin/python experiments/004-robokop-discovery-utility/run_athena_baseline.py
.venv/bin/python experiments/004-robokop-discovery-utility/summarize_results.py
.venv/bin/python experiments/004-robokop-discovery-utility/match_candidates_to_cbr.py
```

The Athena script treats Athena concept IDs as local vocabulary identifiers, not as public ontology CURIEs. It resolves concept metadata from `CONCEPT.csv`, extracts valid direct relationships from `CONCEPT_RELATIONSHIP.csv`, and separates administrative mappings from semantic neighbourhood edges.

The final script performs a deliberately conservative lexical screen against labels and descriptions in the real CBR v2 codebook. It is not treated as proof of semantic equivalence; it identifies candidate-variable pairs for review and exposes whether ROBOKOP proposals lead back to data CBR holds.

## Classification vocabulary

Every candidate relationship will ultimately be classified as:

- new and useful;
- already discoverable through SNOMED;
- relevant but too broad;
- unsupported or unclear;
- irrelevant.

## Decision rule

Adopt the adapter only if ROBOKOP consistently supplies defensible discoveries absent from direct SNOMED traversal, with usable provenance and enough CBR-variable coverage to justify implementation and maintenance.

## Result

The live pilot is complete. See [RESULTS.md](RESULTS.md) for the evidence and decision. ROBOKOP/Biolink is retained as a selective external proposal route, not adopted as CBR's primary discovery engine.
