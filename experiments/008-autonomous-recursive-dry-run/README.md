# Experiment 008 — autonomous recursive cardiometabolic dry run

This experiment deliberately removes the manually curated evidence-answer and reviewed-seed tables from model input. The hosted model extracts answers from raw authoritative passages and selects only from Athena-generated SNOMED candidates. Deterministic code validates the selections, traverses Athena, intersects results with CBR mappings, repeats expansion from reached concepts, and queries ROBOKOP through TRAPI.

The curated domain pack is an evaluation reference only and is not read by `run_pipeline.py`.

## Required backend secret

Set `CBR_LLM_API_KEY` in the execution shell. Never add it to this directory, command arguments, logs, or Git.

The VM launcher can alternatively read `/home/shriya/projects/cbr-graph-explorer-research/secrets/llm_api_key`. The entire `secrets/` directory is excluded from Git; protect the directory with mode `700` and the key file with mode `600`.

## Stages

1. LLM evidence-answer extraction with source quotations.
2. Deterministic Athena SNOMED candidate generation.
3. LLM provisional seed selection from supplied IDs only.
4. Deterministic seed validation.
5. Exact and bounded hierarchy-to-CBR retrieval.
6. Non-taxonomic relationship-to-CBR retrieval.
7. One recursive expansion from newly reached CBR concepts.
8. ROBOKOP TRAPI `related_to` probe with raw responses retained.

All model responses are proposals. The output is not clinician-approved truth.
