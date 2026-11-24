# PhenDisco

**Paper:** PhenDisco: phenotype discovery system for the database of genotypes and phenotypes
**Source:** https://pmc.ncbi.nlm.nih.gov/articles/PMC3912702/
**Disposition:** Baseline

## Pass 1 — Descriptive reconstruction

PhenDisco addresses heterogeneous phenotype-variable naming and study discovery in dbGaP. It uses variable descriptions rather than relying only on variable names, decomposes descriptions into semantic roles, maps extracted topics to UMLS, and ranks study-level results using field-aware text retrieval.

Its semantic-role model distinguishes aspects such as:

- theme or topic;
- subject of information;
- event;
- linkage.

This prevents a variable such as “father diagnosed with lung cancer” from being interpreted as a lung-cancer diagnosis for the participant.

The evaluation primarily concerns ranked study retrieval. It does not evaluate typed indirect biomedical relationships, evidence provenance, or variable-level exploratory graph paths.

## Pass 2 — CBR translation

### Adopt

- Use descriptions as primary semantic evidence when names are cryptic.
- Preserve the subject, topic, event, and contextual roles of a variable.
- Treat metadata standardisation as more than renaming.

### Use as a baseline

- Field-aware lexical retrieval with terminology expansion.

### Do not treat as sufficient

- Equal-weight text ranking is not clinically informed.
- Study retrieval does not solve variable-level contextual discovery.
- UMLS mapping alone does not explain why indirectly related variables should be recommended.

## Main CBR lesson

Reliable discovery begins with faithful semantic representation. CBR’s primary mapping plus typed qualifiers already moves in this direction, but the completeness and provenance of those roles must be audited.
