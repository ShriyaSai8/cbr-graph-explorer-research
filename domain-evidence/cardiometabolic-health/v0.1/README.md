# Cardiometabolic Health domain evidence pack

Version: 0.1.0
Status: draft; clinician review pending
Built: 2026-12-08

This pack grounds domain-first CBR variable discovery in traceable authoritative sources. It contains 4 sources, 6 competency questions and 28 source-specific evidence assertions.

## Files

- `domain.json`: domain definition and scope controls.
- `source_registry.csv`: authorities and documents used.
- `competency_questions.json`: questions the domain-discovery workflow will ask.
- `evidence_assertions.csv`: reviewable evidence table.
- `evidence_assertions.jsonl`: machine-readable agent input.

## Interpretation

The assertions are candidate answers to domain questions. They do not yet establish CBR memberships. The next stages are ontology normalization, matching against CBR mapped concepts, deterministic path construction and clinician review.

## Known gap

The anatomical-structure and physiological-function questions are not adequately grounded by the initial guideline set. They require dedicated anatomy/physiology resources and explicit clinician scope decisions before use.
