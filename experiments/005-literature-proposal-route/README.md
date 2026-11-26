# Experiment 005 — Literature proposal route

## Question

Can the literature agent propose defensible relationships between real CBR subgroups and the predefined **Cardiometabolic Health** domain, while preserving the exact evidence, study context, and important limitations?

This experiment evaluates literature as **one independent candidate-proposal route**. A literature proposal is not a domain membership decision. It must subsequently be compared with ontology evidence, CBR metadata, deterministic rules, and clinician review.

## Why these cases

The pilot uses three real CBR subgroups chosen to exercise different semantic relationships:

1. **Glucose Profile** (`subgroup:bbc:1`) — direct biomarkers and measurements of cardiometabolic state.
2. **Body Physical Examination** (`subgroup:clinical:3`) — a heterogeneous subgroup containing relevant anthropometric measurements as well as variables that should not inherit relevance automatically.
3. **Global Physical Activity Questionnaire** (`subgroup:clinical:12`) — behavioural exposure and intervention-related evidence rather than a direct measurement of cardiometabolic state.

This deliberately tests whether the agent can avoid the invalid shortcut “one relevant variable means the entire subgroup is relevant.”

## Two-phase design

### Phase A — frozen benchmark

- Retrieve official PubMed records for a small, declared set of papers.
- Record exact supporting passages.
- Classify the relationship, scope, population, source type, and caveats.
- Include negative and partial judgements, not only confirming evidence.
- Validate that every quoted passage occurs verbatim in the retrieved record.

The benchmark is human-curated because an LLM must not grade its own output.

### Phase B — agent comparison

Run the existing PubMed + Europe PMC literature agent on the same three cases and compare its output with the frozen benchmark. The comparison must measure:

- paper retrieval;
- exact-passage fidelity;
- relation classification;
- subgroup-versus-variable scope;
- population/context extraction;
- rejection of mere co-mention;
- calibration of `support`, `partial`, `contextual`, `contradictory`, and `insufficient` outcomes.

Phase B was executed on 24 November 2026 using the configured Qwen model. Two cases completed under the original configuration. GPAQ exposed repeatable monolithic-output truncation; after bounding the screening batch to six papers, it also completed. The failed attempts are retained as experimental evidence rather than hidden.

## Controlled relationship vocabulary

| Relation | Meaning |
|---|---|
| `MEASURE_OF_DOMAIN_STATE` | The variable directly measures a state or marker within the domain. |
| `RISK_INDICATOR` | The variable is used to indicate or stratify domain-related risk. |
| `BEHAVIOURAL_DETERMINANT` | The behaviour is associated with or may influence domain outcomes. |
| `INTERVENTION_TARGET` | Changing the variable/behaviour is evaluated as a way to change domain outcomes. |
| `CONTEXTUAL_ASSOCIATION` | The source establishes context but does not justify a direct membership assertion. |

Multiple relationships may apply, but each must be backed by a specific passage.

## Decision rule

The agent may propose a relationship only when the evidence passage states or entails the relationship. Mere co-occurrence of a CBR variable term and a domain term is not sufficient.

The output must distinguish:

- **variable-level support** — evidence applies to named variables in the subgroup;
- **partial subgroup support** — only a subset is supported;
- **whole-subgroup support** — every eligible variable is covered, which should be rare;
- **context only** — relevant background without membership support.

## Result summary

The frozen sources support all three routes, but in different ways:

- Glucose Profile has direct measurement-level evidence for fasting glucose and HbA1c; the selected paper does not explicitly support every subgroup variable.
- Body Physical Examination receives strong evidence for waist circumference and related adiposity indices, but not for all 46 measurements. Its correct outcome is partial subgroup support.
- GPAQ receives strong behavioural/intervention evidence from a clinical scientific statement, while a systematic-review overview also requires a low-certainty caveat for sedentary-behaviour evidence.

This is already a useful methodological result: literature evidence should attach first to supported variables or variable families, and only then be aggregated to subgroup membership with explicit coverage.

See `RESULTS.md` for the full assessment. None of the six frozen benchmark papers appeared in the live retrieved set, despite the discovery of alternative supporting sources. The run therefore validates the provenance pipeline but not retrieval recall.

## Files

- `input/cases.json` — frozen real-CBR test cases.
- `benchmark/evidence.json` — manually adjudicated benchmark records.
- `scripts/retrieve_pubmed.py` — reproducible official PubMed retrieval.
- `scripts/validate_benchmark.py` — deterministic provenance and schema checks.
- `source_snapshot/` — the exact literature-agent source, configuration, and schema used for the live run.
- `output/pubmed_records.json` — retrieved records generated by the script.
- `output/validation_report.json` — generated validation report.
- `output/agent_run_status.json` — Phase B execution state.

## Limitations

- The benchmark is intentionally small and is not a systematic review.
- Abstract evidence is less detailed than full-text evidence.
- Study populations are not assumed to generalize automatically to CBR's Indian cohorts.
- Evidence quality and relationship relevance are separate dimensions.
- Clinician approval remains required before a proposal becomes an accepted membership.

## Decision impact

Retain literature as an independent proposal route, but require exact provenance, variable-level scope, source context, and deterministic validation. Do not allow the literature agent to convert retrieved papers directly into accepted domain memberships.
