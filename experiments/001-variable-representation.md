# Experiment 001: Variable Representation

## Question

Does a foundational or scientific ontology add practical value beyond CBR’s current SNOMED mappings and a purpose-built metadata schema?

## Source variable

`pulse_bp_lying_systolic_right_arm` from `Clinical.xlsx`, sheet `Main`, row 23.

The source records clinician-measured systolic blood pressure in the right arm in the lying position, datatype `float`, and a validation range of 50–300. It does not record unit, device, visit, number of readings, or aggregation rule.

The separate clinical mapping links the field to:

- systolic blood pressure;
- supine decubitus;
- right upper arm structure.

## Representations compared

1. Existing CBR codebook plus SNOMED mapping
2. Explicit CBR metadata schema
3. Semanticscience Integrated Ontology pattern
4. CMEO/BFO-style pattern

## Result

The CBR-specific schema produces the greatest immediate practical gain by making context, provenance, validation, and missingness explicit. SIO and CMEO/BFO provide stronger formal distinctions but require alignment and ontology governance without yet demonstrating additional user-visible capability.

## Decision

- Proceed with a CBR variable metadata profile.
- Preserve SIO and CMEO/BFO as possible alignment targets.
- Do not adopt an upper ontology until a competency question demonstrates the need.
- Do not infer missing source metadata from clinical convention.

## Detailed record

The complete working record is maintained in Notion:

https://app.notion.com/p/421ba51bdeb081c19096c7e62281cb0a
