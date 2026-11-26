# CBR metadata profile pilot

## Purpose

This pilot shows what a CBR metadata layer could look like around the existing codebooks and SNOMED/OMOP mappings. It is **not a replacement for SNOMED CT** and it is **not yet a CBR ontology**.

The profile joins four kinds of information that currently answer different questions:

1. **CBR structure** — cohort, instrument, subgroup, variable and source field.
2. **Data representation** — datatype, answer set, validation rule and recorded unit.
3. **Clinical semantics** — primary SNOMED concept plus qualifier relationships.
4. **Governance and provenance** — where each assertion came from, its review state, and what remains unknown.

The two worked examples deliberately use contrasting subgroups:

- `Blood Pressure Measurement`: clinician-measured physiological data.
- `Global Physical Activity Questionnaire`: self-reported behavioural data.

Each JSON contains a representative subset of three variables, not the complete subgroup.

## Proposed record hierarchy

```text
CBR metadata profile
├── subgroup identity and scope
├── collection model
├── representative variables
│   ├── source identity
│   ├── value representation
│   ├── primary clinical concept
│   ├── semantic qualifiers
│   ├── collection context
│   ├── provenance
│   └── uncertainty / missing metadata
└── derived subgroup summary
```

## Assertion states

| State | Meaning |
|---|---|
| `source_assertion` | Directly present in an authoritative CBR codebook or mapping file. |
| `derived_summary` | Deterministically summarized from source assertions. |
| `proposed` | Suggested by an algorithm or reviewer but not approved. |
| `approved` | Explicitly accepted through the relevant review process. |
| `unknown` | Not recorded; it must not be silently inferred. |

## Design rules

- Preserve the CBR local variable as the source record.
- Represent `Maps To` as the variable's primary clinical concept.
- Represent every other mapping relationship as a qualifier of that primary concept.
- Keep Athena concept IDs, vocabulary names and relationship concept IDs distinct.
- Record the source of every assertion.
- Keep source facts separate from deterministic summaries and future proposals.
- Use `null` plus an explicit status for missing metadata.
- Do not infer that two variables are analytically compatible merely because they share a SNOMED concept.

## What this enables

### Representation

- What does this variable mean?
- What additional context changes that meaning?
- How was it collected and represented?
- Which details are known, missing or only proposed?

### Discovery

- Retrieve variables by primary clinical concept or qualifier.
- Distinguish physical activity by intensity, setting and life stage.
- Distinguish blood-pressure measurements by posture, site and laterality.

### Harmonisation screening

The profile can identify obvious metadata agreements or conflicts—such as datatype, unit, method, site, life stage or answer set. It cannot establish empirical comparability, participant overlap, missingness or statistical poolability without data-derived evidence.

## Source files used

- `assets/codebook/v2/codebook.json`
- `assets/codebook/json/Codebook_Clinical.json`
- `assets/concept-mappings/Mappings_Clinical.json`

The examples preserve source gaps and expose one identifier-alignment issue: legacy local codes in `Mappings_Clinical.json` do not always equal the canonical `localConceptId` in codebook v2. Both values are retained rather than silently reconciled.
