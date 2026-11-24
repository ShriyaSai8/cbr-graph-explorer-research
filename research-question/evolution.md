# Research Question Evolution

## Original question

> How can CBR help researchers discover relevant variables they do not know exist or know how to search for?

The original proposal used predefined health domains, SNOMED relationships, ontology traversal, literature retrieval, and clinician review to recommend related variables.

## Why the question changed

The literature review revealed two missing problems around discovery:

- A recommendation is only as reliable as the representation of the source variable.
- Two related variables are not necessarily comparable or suitable for joint analysis.

## Revised overarching question

> How can heterogeneous CBR variables be represented, discovered, and assessed for potential harmonisation across cohorts using transparent, provenance-aware metadata?

## Three research questions

### Representation

> How can CBR preserve the complete meaning and collection context of each variable in a machine-actionable form?

Required concerns include source metadata, clinical construct, qualifiers, unit, value domain, respondent, specimen, collection method, device, timepoint, derivation, aggregation, provenance, and validation status.

### Discovery

> How can researchers discover variables that are equivalent, related, or contextually relevant, including variables they did not know how to search for?

Candidate routes include lexical retrieval, terminology equivalence, ontology traversal, federated biomedical knowledge graphs, literature associations, and curated navigation facets.

### Harmonisation readiness

> How can CBR determine whether selected variables are potentially comparable, require transformation, or should remain analytically distinct before participant-level data are accessed?

This is a metadata-level assessment, not a guarantee of statistical harmonisation.

## Relationship among the questions

```text
Representation
  ├── enables Discovery
  └── enables Harmonisation-readiness assessment

Discovery
  └── identifies candidates for selection

Selection
  └── triggers comparability assessment
```

Discovery should remain broad enough to encourage exploration. Harmonisation assessment should remain cautious enough to avoid invalid equivalence claims.
