# psHarmonize

**Paper:** psHarmonize: Facilitating reproducible large-scale pre-statistical data harmonization and documentation in R
**Source:** https://pmc.ncbi.nlm.nih.gov/articles/PMC11368672/
**Year:** 2024
**Review status:** Targeted initial review; full two-pass analysis pending
**Provisional disposition:** Adapt the workflow, not necessarily the R package

## Why it was selected

The work is directly relevant to onboarding additional cohorts into CBR. It harmonised 43 variables across sixteen dementia-risk cohorts, including blood pressure, BMI, HbA1c, glucose, cholesterol, physical activity, smoking, alcohol, dementia, and cardiovascular outcomes.

## Descriptive reconstruction

The authors treat harmonisation as a pre-statistical workflow:

1. define the research question and desired common variables;
2. inventory cohort source variables;
3. choose common units and categorical representations;
4. record source-to-target mappings, recodes, transformations, and notes in a harmonisation sheet;
5. execute those instructions reproducibly; and
6. generate reports comparing source and harmonised values for quality assurance.

The harmonisation sheet is both executable input and a central decision record. It preserves cohort, visit, source variable, target variable, transformation instructions, units, permissible values, and notes.

## CBR translation

CBR does not need to adopt `psHarmonize` merely because it is implemented in R. The transferable contribution is its onboarding contract.

For each incoming-cohort variable, CBR should retain:

- original cohort and field identifier;
- label and description;
- instrument, subgroup, visit, and timepoint;
- datatype, unit, answer categories, and missing-value codes;
- collection and aggregation protocol;
- candidate CBR construct or variable;
- required conversion, recoding, or derivation;
- reviewer decision and rationale; and
- assertion and transformation provenance.

The CBR metadata profile could become the target specification to which an incoming cohort maps while preserving the untouched source representation.

## Important clarification about distributions

The paper generated descriptive summaries and plots from raw and harmonised data. These were used to guide decisions and verify that transformations behaved sensibly.

This does not imply that different cohort distributions automatically make identically defined variables incompatible. Age, recruitment, and population differences may be handled by the research design. For CBR, observed distributions should primarily serve transformation quality assurance and later research-specific assessment, not act as a universal semantic-equivalence gate.

## CBR takeaway

Experiment 002 is better described as **pre-statistical compatibility screening**. Its output should say what matches, what differs, what transformation is possible, and what remains subject to expert or researcher judgement.

## Questions for the full review

- Which exact harmonisation-sheet fields should be incorporated into the CBR metadata profile?
- Which decisions were made centrally and which remained cohort-specific?
- How did the team distinguish a permissible transformation from a construct mismatch?
- Which quality checks can be performed locally without exposing participant-level data?
- How should multiple research-project-specific harmonisations coexist without overwriting the original variable?
