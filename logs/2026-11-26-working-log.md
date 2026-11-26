# Working log — 2026-11-26

## Objective

Consolidate the recent metadata and harmonisation work into the research repository so that the project maintains a reproducible trail even if a live demonstration is deferred.

## Work completed

### Metadata-profile pilot

Designed a provisional CBR metadata profile for two contrasting Clinical Assessment subgroups:

- Blood Pressure Measurement;
- Global Physical Activity Questionnaire.

The examples separate CBR identity, value representation, SNOMED primary concepts and qualifiers, collection context, provenance, review state, and explicit unknowns. They are illustrative subsets, not complete subgroup exports and not a new CBR ontology.

### Experiment 002 reassessment

Clarified that the experiment tests semantic and procedural compatibility at the metadata level. Different cohort populations or observed distributions do not automatically invalidate harmonisation. Research-specific statistical use remains a researcher decision.

### Literature extension

Added targeted initial reviews of:

- `psHarmonize` (2024), which provides a practical model for centrally documenting cross-cohort mappings, transformations, and decisions;
- SONAR (2025), which combines semantic and participant-value distribution signals to predict variable correspondence.

These sources expose three distinct tasks:

1. proposing which variables correspond;
2. documenting and executing pre-statistical transformations;
3. deciding how harmonised data should be used in a specific analysis.

## Decisions

- Do not force a live demo before the underlying research record is coherent.
- Use the existing `cbr-graph-explorer-research` repository as the authoritative trail.
- Preserve original CBR and incoming-cohort variables even when a harmonised target is created.
- Treat distributions as a possible matching signal or transformation-quality check, not a universal semantic-compatibility rule.
- Do not commit or push this consolidation until the repository diff has been reviewed.

## Open questions

- What is the minimum metadata contract CBR will require from an incoming cohort?
- Should harmonisation targets be global CBR constructs or project-specific outputs?
- Which transformations can be automatically approved, and which require domain review?
- Can approved aggregate summaries support local quality assurance when participant-level data cannot leave the cohort?
- How should multiple valid mappings and transformations be versioned?

## Next step

Review the staged repository diff, then decide whether to commit the consolidation as one documentation checkpoint.
