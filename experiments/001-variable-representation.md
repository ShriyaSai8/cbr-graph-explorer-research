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

## Inputs and evidence

- Authoritative CBR codebook workbook: `assets/codebook/excel/Clinical.xlsx`
- Variable label and description from sheet `Main`, row 23
- CBR clinical concept mapping for the same local variable
- Published descriptions of SIO, BFO, and the CMEO architecture

The experiment used metadata only. No participant-level values were accessed.

## Method

The same variable was represented four ways and assessed against the project’s practical questions:

1. Can the representation preserve the measured property, anatomical site, body position, unit, datatype, protocol, timepoint, provenance, and known missing metadata?
2. Can it distinguish source assertions from terminology mappings and later inferences?
3. Does it support variable discovery or cross-cohort comparison more effectively than the current representation?
4. What additional modelling and governance would CBR have to maintain?

### Representation A: existing CBR model

The codebook describes the local field, while its semantic mapping decomposes the meaning into a primary concept and qualifiers. This preserves substantially more meaning than a single flat label. However, relevant metadata remain distributed across files, and absent properties are not represented explicitly.

### Representation B: purpose-built CBR metadata profile

The variable is represented as a CBR data element with explicit fields for measured property, value representation, unit, anatomical site, body position, protocol, temporal context, provenance, validation constraints, terminology mappings, and evidence status. Unknown properties remain explicitly unknown rather than being inferred.

### Representation C: SIO-style model

The variable can be expressed through distinctions among a measurement process, an observed attribute, a value, and a unit. This is formally useful, but adopting it would require alignment rules and would not by itself supply missing collection metadata.

### Representation D: CMEO/BFO-style model

This representation separates the measurement process, information content entity, quality being measured, participant role, protocol, and study context. It offers the strongest ontological distinctions, but it also introduces the greatest modelling and governance burden.

## Assessment

| Criterion | Existing CBR | CBR profile | SIO-style | CMEO/BFO-style |
|---|---|---|---|---|
| Preserves current mapped meaning | Strong | Strong | Strong after alignment | Strong after alignment |
| Makes missing metadata explicit | Weak | Strong | Possible | Possible |
| Supports provenance per assertion | Limited | Strong | Possible | Strong |
| Immediate implementation cost | Low | Moderate | Moderate–high | High |
| Demonstrated additional user value | Baseline | Strong | Not yet demonstrated | Not yet demonstrated |

## Interpretation

The experiment does not show that SIO, BFO, or CMEO are unsuitable. It shows that an upper-ontology commitment is premature unless a concrete competency question requires distinctions that the CBR profile cannot express. The immediate problem is not the absence of a more abstract ontology; it is the absence of one explicit, provenance-aware metadata representation joining CBR’s existing evidence.

## Limitations

- Only one variable was modelled.
- The source workbook omits several collection details, so no representation can recover them reliably.
- The comparison assessed modelling utility, not retrieval performance or clinician usability.
- The experiment did not test a real incoming cohort.

## Next step

Apply the proposed CBR metadata profile to a complete Blood Pressure Measurement subgroup. Record which fields can be populated deterministically, which require additional source documentation, and which remain unknown.
