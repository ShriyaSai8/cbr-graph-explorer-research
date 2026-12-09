# Cytoscape representation experiment

## Purpose

This experiment tests how the CBR semantic mapping catalogue behaves as a visible network before a graph database or production representation is selected.

The export preserves the mapping semantics:

- every semantic mapping edge starts at a CBR local concept;
- `Maps To` identifies the primary mapped concept;
- every other mapping relationship represents a qualifier attached directly to the same CBR local concept;
- qualifier concepts are not represented as children of the primary concept.

## Generated networks

1. `mapping_only_full.graphml` contains only CBR local concepts, mapped concepts and semantic mapping edges.
2. `contextual_full.graphml` adds dataset and subgroup nodes to the complete mapping network.
3. `contextual_clinical_pilot.graphml` is a smaller multi-instrument network for learning Cytoscape and testing layouts.
4. `contextual_tutorial_pilot.graphml` is the recommended first import. It contains selected cardiovascular, metabolic and physical-function subgroups and is small enough to style interactively.

Each GraphML network has matching node and edge CSV files. GraphML is the simplest Cytoscape import route; the CSV files make the transformation inspectable and portable to other tools.

## Run

```bash
python prepare_cytoscape_networks.py \
  --catalogue ../../outputs/019fe9fe-master-mapping-catalogue/CBR_Master_Semantic_Mapping_Catalogue.xlsx \
  --output-dir ../../outputs/019fe9fe-cytoscape-experiment
```

## First Cytoscape session

1. Open Cytoscape Desktop.
2. Use **File > Import > Network from File**.
3. Open `contextual_tutorial_pilot.graphml` first.
4. Set the node label to the `label` column.
5. Map node fill colour to `node_type`.
6. Map edge colour to `edge_role` and edge label to `relationship_label` only while inspecting selected edges.
7. Try the **Prefuse Force Directed**, **yFiles Organic** if installed, and **Group Attributes Layout** layouts.
8. Filter by `dataset`, `subgroup`, `edge_role` and `interaction`.

## Evaluation questions

- Are primary mappings and qualifiers immediately distinguishable?
- Does adding dataset and subgroup context improve orientation or create clutter?
- Can a user isolate one local concept and understand all its mappings?
- Can shared mapped concepts reveal useful connections between CBR variables?
- Which layouts remain readable as the network expands?
- Are provenance fields visible without overwhelming the canvas?
- Which information belongs on the graph, in the side panel, or only in an export?

The experiment evaluates representation and interaction. It does not yet add SNOMED-to-SNOMED ontology relationships.
