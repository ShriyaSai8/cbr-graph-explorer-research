# Biomedical Translator Ecosystem Review

**Status:** In progress

The discovery architecture cannot be finalized until CBR evaluates the existing biomedical graph infrastructure used by Dug and related systems.

## Stack

### Biolink Model

A high-level schema for biomedical entities, predicates, qualifiers, evidence, provenance, and knowledge levels. It does not supply facts or perform reasoning.

Source: https://github.com/biolink/biolink-model

### TRAPI

The Translator Reasoner API standardizes graph questions, returned knowledge graphs, result bindings, evidence, provenance, and scores.

Source: https://github.com/NCATSTranslator/ReasonerAPI

### Knowledge Providers

Services that expose specialized biomedical knowledge sources using Translator conventions.

### Autonomous Relay Agents and System

Agents query Knowledge Providers, integrate and reason over results, and return answers for consolidation and presentation.

Source: https://ncatstranslator.github.io/TranslatorTechnicalDocumentation/

### ROBOKOP

A biomedical knowledge graph and reasoning system that integrates many sources, generates and ranks answer subgraphs, preserves source information, and supports entity resolution.

Sources:

- https://github.com/NCATS-Gamma/robokop
- https://robokop.renci.org/developer-tools

### TranQL

An earlier SQL-like language for interactive exploration of federated graph services using Biolink concepts. Its repository describes it as alpha and references an older Translator API, so it should be studied as historical Dug infrastructure rather than assumed to be the current CBR interface.

Source: https://github.com/NCATS-Tangerine/tranql

## CBR integration hypotheses

1. CBR consumes Translator/ROBOKOP knowledge using mapped clinical concepts.
2. CBR represents its discovery and evidence layer using Biolink.
3. CBR exposes a controlled internal Knowledge Provider for variable-level metadata.
4. CBR adopts only selected standards rather than the complete stack.

## Required experiments

1. Map representative CBR nodes, edges, proposals, and review decisions to Biolink.
2. Query current TRAPI/ROBOKOP services using systolic blood pressure, physical activity, and HbA1c.
3. Compare candidates from SNOMED, Translator/ROBOKOP, literature, and lexical retrieval.
4. Build a minimal local TRAPI endpoint only if the earlier tests justify it.

## Decision not yet made

Biolink compatibility, TRAPI adoption, and CBR Knowledge Provider status remain unresolved.
