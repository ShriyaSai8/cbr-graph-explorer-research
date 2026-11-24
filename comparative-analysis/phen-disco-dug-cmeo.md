# Comparative Analysis: PhenDisco, Dug, and CMEO

| Dimension | PhenDisco | Dug | CMEO |
|---|---|---|---|
| Primary problem | Standardise phenotype metadata and retrieve studies | Discover variables across lexical and biomedical relationships | Represent study metadata and assess variable alignment |
| Representation | Semantic-role decomposition and UMLS | Ontology annotations plus KG expansion | Layered formal metadata ontology |
| Retrieval | Field-aware lexical ranking | Weighted lexical retrieval over enriched metadata | SPARQL over metadata graphs |
| Indirect discovery | Limited | Central capability | Not the main objective |
| Provenance | Limited | KG and literature provenance where available | Ontology and metadata provenance |
| Comparability | No | No | Metadata-level assessment |
| Main evaluation | Preliminary study retrieval | Synonym/equivalent-variable recovery | Competency-question verification and expert review |

## Combined lesson

```text
PhenDisco → preserve variable meaning
Dug       → discover and explain related knowledge
CMEO      → assess whether selected variables may align
```

No single system solves CBR’s complete problem. Together, they motivate a workflow of representation, discovery, and harmonisation readiness.

## Research gap

CBR requires a provenance-separated framework that:

- preserves collection context;
- supports multiple independent discovery routes;
- types the relationship behind every recommendation;
- distinguishes retrieval rank from evidence quality;
- assesses metadata-level comparability after selection;
- preserves uncertainty and clinician decisions.
