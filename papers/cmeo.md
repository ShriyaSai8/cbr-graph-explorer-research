# CMEO

**Paper:** Clinical Metadata Exploration Ontology: a semantic framework for clinical study exploration and variable alignment
**Source:** https://pmc.ncbi.nlm.nih.gov/articles/PMC12798102/
**Disposition:** Unresolved; architecture and competency-question method are highly relevant

## Pass 1 — Descriptive reconstruction

CMEO models structural, descriptive, statistical, and governance metadata for clinical studies. It was developed using the NeOn methodology:

1. knowledge acquisition;
2. requirements specification;
3. ontology modularisation and reuse;
4. formalisation;
5. verification through competency questions.

Its architecture contains:

- a BFO upper-ontology layer;
- reused research and biomedical ontologies such as OBI, OBCS, STATO, DUO, IAO, and RO;
- a study-specific application layer.

CMEO distinguishes a data-element specification, a dataset variable, a measurement process, and an individual measurement datum. It uses metadata-only queries to explore studies and assess possible variable alignment.

### Evaluation boundary

The case study demonstrates representational and query capability across five studies. It does not provide a conventional retrieval-ranking evaluation or establish universal clinical equivalence.

The authors explicitly treat many equivalence judgements as context-dependent and avoid encoding them as universal OWL axioms.

## Pass 2 — CBR translation

### Adopt

- Competency questions as an evaluation contract.
- Separation of specification, collection process, dataset variable, and observation.
- Metadata-level harmonisation assessment before participant-data access.
- Explicit representation of units, timepoints, devices, permissible values, derivations, and governance.

### Investigate

- Whether CMEO terms or selected research ontologies add value beyond a CBR-specific schema.
- Whether a BFO-aligned architecture is justified despite CBR’s SNOMED/OMOP foundation.

### Do not assume

- Metadata compatibility guarantees empirical compatibility.
- A shared terminology parent makes two measurements analytically interchangeable.
- Formal ontology can recover metadata that was never captured.

## Main CBR lesson

Discovery and comparability are distinct stages. CMEO offers a strong model for the latter, but CBR must demonstrate that its modelling complexity produces practical value.
