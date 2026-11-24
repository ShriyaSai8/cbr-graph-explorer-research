# CBR Graph Explorer Research

This repository records the research, experiments, and design decisions behind the CBR Graph Explorer methodology.

The project began as a variable-discovery problem:

> How can CBR help researchers find relevant variables they do not already know exist or know how to search for?

The literature review expanded this into three connected research problems:

1. **Representation** — What does each variable mean, how was it collected, and which assertions are supported by which sources?
2. **Discovery** — Which other variables may be equivalent, related, or contextually relevant, and why were they recommended?
3. **Harmonisation readiness** — Are selected variables potentially comparable, transformable, or analytically distinct before participant-level data are accessed?

## Repository map

| Directory | Purpose |
|---|---|
| [`research-question/`](research-question/) | Evolution of the project question and scope |
| [`papers/`](papers/) | Paper-specific two-pass reviews and source registry |
| [`comparative-analysis/`](comparative-analysis/) | Cross-paper synthesis and transferable lessons |
| [`infrastructure/`](infrastructure/) | Biolink, TRAPI, ROBOKOP, TranQL, and related standards |
| [`methodology/`](methodology/) | Provisional CBR methodology and open design decisions |
| [`experiments/`](experiments/) | Controlled experiments, assumptions, results, and limitations |
| [`decisions/`](decisions/) | Decision log with rationale and status |
| [`roadmap/`](roadmap/) | Work planned before the demonstration and later phases |

## Current position

- PhenDisco, Dug, and CMEO have been reviewed in depth.
- The previous domain-classification and agent architecture is treated as a historical hypothesis, not the default methodology.
- A provenance-aware CBR variable metadata profile is the first proposed implementation deliverable.
- The biomedical Translator ecosystem requires a dedicated feasibility review before the discovery architecture is finalized.
- No paper, ontology path, agent output, or graph connection is treated as an automatic clinical truth claim.

## Review convention

Each core paper is assessed in two passes:

1. **Descriptive reconstruction** — what the authors built, how it works, how relevance is defined, and what the evaluation demonstrates.
2. **CBR translation** — what CBR should adopt, adapt, use as a baseline, reject, or leave unresolved.

Status labels in the source registry distinguish complete analysis from contextual reading and planned work.

## Evidence rules

- Preserve the original source and provenance of each assertion.
- Separate source metadata, terminology mappings, external knowledge, generated proposals, and clinician decisions.
- Distinguish semantic relevance from analytical comparability.
- Do not infer missing source metadata from clinical convention without marking it as an inference.
- Do not claim empirical compatibility without participant-level data or approved aggregate evidence.
