# Cardiometabolic domain-first discovery pilot

## Question

Can evidence-backed answers to cardiometabolic competency questions be normalized to reviewed SNOMED/OMOP concepts and then used to retrieve CBR variables through exact, one-hop, or two-hop subsumption?

This experiment uses two competency questions from the cardiometabolic evidence pack:

- `CM-MEASURE-01`: Which clinical measurements are central to cardiometabolic health?
- `CM-BEHAV-01`: Which behaviours or exposures materially influence cardiometabolic health?

## Pipeline

1. Authoritative-source assertions provide domain answers.
2. Exact Athena name/synonym search proposes normalization candidates.
3. A reviewed seed table records the accepted concept, semantic role, caveat, and rationale.
4. `CONCEPT_ANCESTOR` retrieves mapped CBR concepts at distance 0–2.
5. The CBR semantic mapping catalogue resolves those concepts to local variables.
6. Every result retains its source assertion, reviewed seed, hierarchy distance, mapped concept, mapping relationship, and mapping source file.

## Results

- 16 accepted seed records, including caveated alternatives where one phrase has multiple legitimate semantic senses.
- 117 evidence-chain rows.
- 87 distinct CBR variables across 9 subgroups.
- 14 distinct mapped concepts reached.
- 49 variables were reached exactly, 33 at one level, and 6 at two levels. Distance totals overlap where one variable is supported by more than one answer path.
- All six two-hop hierarchy paths were reconstructed with their intermediate concepts.

Strong coverage came from:

- Physical activity: 46 GPAQ variables through an exact concept match.
- Blood pressure: 22 variables at one level and 6 at two levels, spanning Blood Pressure Measurement and autonomic-function subgroups.
- Hypertension: 5 variables.
- Hyperlipidaemia: 4 variables.
- Tobacco: 3 variables.
- Body mass index: 1 variable.

No bounded taxonomic path was found for the reviewed sleep, diet, harmful-alcohol-use, obesity/overweight, or blood-glucose seeds. This does **not** establish irrelevance. CBR contains related measurements and behaviours, but exact/ancestor traversal does not connect them within two levels. These misses identify where other routes are required: non-taxonomic ontology relations, alternate reviewed seeds, cross-vocabulary equivalence, or literature-supported proposals.

## Key methodological finding

Lexical uniqueness is not semantic validity. The first normalization pass incorrectly made a seemingly unambiguous selection for “tobacco use” because a standard LOINC duration observation was the only standard exact candidate. Production normalization must therefore consider vocabulary, semantic class, intended role, and review status—not candidate count alone.

Likewise, ontology reach is proposal evidence, not an automatic domain-membership decision.

## Files

- `domain_to_cbr_evidence_chains.csv`: primary auditable result.
- `reviewed_seed_decisions.csv`: explicit normalization decisions and caveats.
- `coverage_by_seed_and_distance.csv`: compact coverage evaluation.
- `resolved_two_hop_paths.csv`: explicit intermediate concepts for two-hop paths.
- `domain_to_cbr_evidence_graph.graphml`: Cytoscape-ready evidence graph.
- `visualization_nodes.csv` and `visualization_edges.csv`: tool-neutral visualization tables.
- `summary.json`: machine-readable headline results and limitations.

## Interpretation boundary

- A retrieved variable is a candidate for review, not a validated domain member.
- Taxonomic paths encode subsumption only; they do not prove causal, functional, or clinical association.
- All paths must remain visible in the reviewer interface.
- Seeds marked `ACCEPTED_WITH_CAVEAT` require clinician or ontology review before production use.
- Literature-derived and non-taxonomic relationships are deliberately excluded from this run so their incremental contribution can be evaluated separately.
