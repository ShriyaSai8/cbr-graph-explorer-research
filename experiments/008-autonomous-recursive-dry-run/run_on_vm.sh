#!/usr/bin/env bash
set -euo pipefail

project_root="/home/shriya/projects/cbr-graph-explorer-research"
secret_file="${CBR_LLM_SECRET_FILE:-${project_root}/secrets/llm_api_key}"
if [[ -z "${CBR_LLM_API_KEY:-}" && -r "${secret_file}" ]]; then
  CBR_LLM_API_KEY="$(<"${secret_file}")"
  export CBR_LLM_API_KEY
fi
: "${CBR_LLM_API_KEY:?Export CBR_LLM_API_KEY or create the protected backend secret file.}"

cd "${project_root}/experiments/008-autonomous-recursive-dry-run"
python3 run_pipeline.py \
  --concept /home/shriya/projects/Athena_Vocab/CONCEPT.csv \
  --synonym /home/shriya/projects/Athena_Vocab/CONCEPT_SYNONYM.csv \
  --ancestor /home/shriya/projects/Athena_Vocab/CONCEPT_ANCESTOR.csv \
  --relationships /home/shriya/projects/Athena_Vocab/CONCEPT_RELATIONSHIP.csv \
  --cbr "${project_root}/CBR_Master_Semantic_Mapping_Catalogue.xlsx" \
  --output output/latest
