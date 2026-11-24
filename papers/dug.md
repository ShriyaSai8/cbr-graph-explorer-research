# Dug

**Paper:** Dug: a semantic search engine leveraging peer-reviewed knowledge to query biomedical data repositories
**Source:** https://pmc.ncbi.nlm.nih.gov/articles/PMC9991886/
**Disposition:** Adapt

## Pass 1 — Descriptive reconstruction

Dug enriches biomedical variable metadata with ontology annotations and knowledge-graph expansions. Its pipeline uses NLP annotation, normalized biomedical concepts, predefined graph-query templates, ROBOKOP/Translator infrastructure, provenance-bearing relationships, and weighted Elasticsearch retrieval.

It separates:

- original metadata text;
- ontology synonyms;
- graph-expanded concept names.

Exact source-text matches are ranked more strongly than broader graph expansions. Returned concepts can include explanation paths and literature provenance where available.

### Evaluation boundary

Dug’s quantitative benchmark most directly validates recovery of synonymous or manually harmonised variables. It does not adequately validate broader contextual recommendations such as behavioural exposures related to disease.

The system improved recall under high lexical diversity, but broader expansion reduced total precision. The authors argue that some apparent false positives may be useful exploratory results; the benchmark cannot fully test that claim.

## Pass 2 — CBR translation

### Adopt

- Variable-level ontology annotation.
- Separation of source text, terminology matches, and graph expansion.
- Human-readable explanation paths.
- Edge-level provenance and supporting literature.
- Offline enrichment followed by fast user-time retrieval.

### Adapt

- Treat graph traversal as one proposal route, not sufficient proof.
- Preserve relationship type, path, evidence, and uncertainty.
- Evaluate contextual relevance with clinician judgements and research tasks.
- Keep biomedical evidence strength separate from lexical ranking.

### Use as a baseline

Dug-style semantic enrichment plus weighted retrieval is an appropriate discovery baseline against which a CBR method should demonstrate improvement.

## Main CBR lesson

Provenance explains why a result was returned, but does not by itself validate that the result is useful or clinically appropriate.
