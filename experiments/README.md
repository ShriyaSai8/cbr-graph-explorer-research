# Experiment Registry

| ID | Experiment | Status | Main result |
|---|---|---|---|
| 001 | [Four representations of a CBR blood-pressure variable](001-variable-representation.md) | Completed | A CBR metadata schema adds immediate value; upper-ontology adoption remains unjustified |
| 002 | [Synthetic cross-cohort comparability pairs](002-synthetic-comparability.md) | Completed as design experiment | Metadata rules distinguish transformation, context mismatch, and review cases |
| 003 | [Biolink mapping feasibility](003-biolink-feasibility/README.md) | Completed on six real CBR variables | Biolink is viable as a selective discovery adapter; normalization coverage is uneven and variable context must remain in CBR |
| 004 | [ROBOKOP discovery utility](004-robokop-discovery-utility/README.md) | Completed as a bounded live-service pilot | ROBOKOP adds selective evidence-backed coverage, but is too uneven and noisy to serve as CBR's primary discovery engine |
| 005 | [Literature proposal route](005-literature-proposal-route/README.md) | Completed on three real CBR subgroups | Provenance validation worked, but benchmark retrieval was 0/6 and monolithic LLM screening was fragile |
| 006 | [Cytoscape representation](006-cytoscape-representation/README.md) | Completed as a representation pilot | Shared mapped concepts expose useful cross-codebook connections; progressive disclosure and explicit provenance are necessary for readability |
| 007 | [Domain-first evidence traversal](007-domain-first-evidence-traversal/output/README.md) | Completed for cardiometabolic health | Reviewed SNOMED seeds reached 87 CBR variables through exact and bounded hierarchy paths, while important misses demonstrated the need for additional discovery routes |
| 008 | [Autonomous recursive dry run](008-autonomous-recursive-dry-run/README.md) | Implemented; inference pending | Tests hosted-LLM evidence extraction and seed selection, deterministic Athena validation, recursive CBR retrieval and ROBOKOP/TRAPI expansion |

Every experiment must record its question, sources, assumptions, method, output, limitations, and decision impact.
