# Experiment 005 Results

## Outcome

The literature route is viable as an **evidence-backed proposal generator**, but this experiment does not justify using it as an autonomous membership classifier.

| CBR subgroup | Retrieved | Supporting | Counter | Mixed | Direct support | Contextual support | LLM attempts |
|---|---:|---:|---:|---:|---:|---:|---:|
| Glucose Profile | 8 | 8 | 0 | 0 | 5 | 3 | 1 |
| Body Physical Examination | 10 | 7 | 0 | 0 | 7 | 0 | 2 |
| Global Physical Activity Questionnaire | 6 | 3 | 2 | 1 | 2 | 1 | 2 |
| **Total** | **24** | **18** | **2** | **1** | **14** | **4** | — |

All three frozen CBR cases eventually produced deterministically validated artifacts. The agent preserved publication identifiers, citations, exact passages, variable IDs, relevance labels, polarity, rationales, source databases, and preprint status. The validator rejected two initially inexact passages and the repair node corrected both.

## Findings

### Provenance validation works

A result cannot enter the validated artifact unless the paper was supplied by retrieval, every variable ID belongs to the selected subgroup, every quoted passage is an exact substring of the supplied record, every retrieved record receives an assessment, and the output conforms to the schema. This is the minimum explainability contract required for the Graph Explorer.

### The agent discovered differently typed relationships

- Glucose Profile produced direct measurement evidence and contextual diabetes-management evidence.
- Body Physical Examination produced support concentrated around BMI, body fat, waist measures, visceral fat, and related derived indices—not all physical-examination variables.
- GPAQ produced direct and contextual evidence connecting physical activity with diabetes, cardiometabolic risk, and cardiopulmonary fitness.

Evidence should therefore attach first to supported variables or variable families and only then be aggregated to subgroup membership with explicit coverage.

### Exact benchmark-paper retrieval was 0/6

Before the live run, six relevant papers were frozen as an independent benchmark. The live queries retrieved **none of those exact six papers**, although they retrieved alternative papers supporting similar relationships.

The experiment demonstrates alternative-evidence discovery but does **not** demonstrate adequate retrieval recall. The current query strategy cannot be treated as comprehensive. The benchmark is small and not a systematic gold standard, so 0/6 is a diagnostic signal rather than a final recall estimate.

### The monolithic screening node is fragile

The first two GPAQ attempts failed before producing an artifact: first with empty/non-JSON model content, then with JSON truncated mid-string. Both literature retrieval nodes worked. Reducing the screen from ten papers to six allowed completion.

The durable solution is to screen one paper or a small bounded batch per node, validate each independently, and aggregate deterministically. A malformed response should not discard every paper in a case.

### Questionnaire query construction is weak

The GPAQ query builder emitted local-code-like phrases such as `gpaq0 early life` and unrelated-looking family-history terms. The broad subgroup-label query rescued the run, but this will not generalize reliably.

Search concepts should combine curated subgroup descriptors, human-readable descriptions, mapped concept names and synonyms, domain vocabulary, controlled expansions, and optionally logged LLM-proposed terms validated before search.

### Counterevidence is possible but retrieval remains proposal-oriented

The artifacts contained 18 supporting, two counterevidence, and one mixed record. Both counterevidence records occurred in the GPAQ case: physical activity did not remain independently associated with the relevant blood-pressure outcome after adjustment in those populations. This is a positive result for polarity handling. However, no counterevidence was found for the other two cases, and the queries remain proposal-oriented. “None retrieved” must never be displayed as “none exists”; deliberate null/contradictory-evidence retrieval is still needed.

### Study context is not yet integrated

Population, region, age, sex, species, study design, sample size, and evidence certainty are not first-class fields in this artifact. The run included non-Indian populations, an animal study in contextual evidence, preprints, reviews, and primary observational studies. These may be useful, but their context must remain visible.

### Relation specificity needs a second validator

Exact quotation does not prove that the model's rationale or relation label is entailed by that quotation. Some Glucose Profile rationales broadened diabetes-management findings into cardiovascular/metabolic support. A specificity validator must assess claim-to-passage entailment, not merely passage existence.

## Decision

Continue developing the literature route with these priorities:

1. replace monolithic screening with per-paper or small-batch LangGraph fan-out/fan-in;
2. build an auditable semantic query-planning node;
3. integrate study-context extraction before relevance adjudication;
4. add a claim-to-passage specificity validator;
5. retrieve counterevidence and null results deliberately;
6. evaluate retrieval on a larger clinician-curated benchmark;
7. keep literature and ontology proposals independent until deterministic comparison.

No domain membership was accepted by this experiment.
