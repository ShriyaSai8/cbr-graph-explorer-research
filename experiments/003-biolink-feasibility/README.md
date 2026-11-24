# Experiment 003: Biolink Mapping Feasibility

## Research question

Can a real CBR variable and its existing SNOMED/OMOP mappings be represented in Biolink without losing clinically meaningful context?

This experiment evaluates Biolink as an interoperability layer. It does not query ROBOKOP or Translator and does not treat a schema-valid representation as clinically correct.

## Pilot input

The pilot uses `pulse_bp_lying_systolic_right_arm` from the CBR Clinical codebook. The input records:

- the CBR variable identifier and description;
- its primary mapped concept;
- its known qualifiers, including body position and anatomical site;
- metadata known to be absent from the source;
- candidate Biolink categories and predicates to test.

Candidate mappings in `input/pulse_bp_lying_systolic_right_arm.json` are hypotheses, not approved mappings. Keeping them in the input makes every modelling choice inspectable and reviewable.

The source mapping identifiers are Athena/OMOP concept IDs taken directly from `Mappings_Clinical.json`. The mapping identifies the target vocabulary as SNOMED, but the fixture does not invent SNOMED concept codes that are absent from that source file.

## What the program checks

The validator uses the Biolink Model Toolkit to determine whether:

1. each proposed category exists in the pinned Biolink Model;
2. each proposed predicate exists and is a Biolink predicate;
3. the proposed subject–predicate–object category combination is schema-valid;
4. candidate categories and predicates have relevant ancestors or mappings;
5. a CBR component has no proposed representation and therefore requires an extension or separate internal field.

The program does **not** prove that a candidate mapping is clinically appropriate. Clinical and semantic review remains a separate step.

## Environment

- Python 3.10 or newer
- `bmt==1.4.6`

BMT releases are pinned to a specific Biolink Model release. The generated report records the installed package version and the model version reported by the toolkit when available.

Version `1.4.6` is pinned because it is the newest release exposed by the package index used to execute this repository. A later version should be adopted only through an explicit, re-run experiment rather than an unrecorded dependency upgrade.

## Run

From the repository root:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r experiments/003-biolink-feasibility/requirements.txt
.venv/bin/python experiments/003-biolink-feasibility/run_experiment.py
```

To use a locally saved Biolink schema rather than the BMT default:

```bash
.venv/bin/python experiments/003-biolink-feasibility/run_experiment.py \
  --schema /path/to/biolink-model.yaml
```

The report is written to:

`experiments/003-biolink-feasibility/output/biolink_feasibility_report.json`

Generated output is excluded from Git by default because it can change with the model version. A reviewed result can later be committed deliberately with its version and interpretation.

## Interpretation vocabulary

| Result | Meaning |
|---|---|
| `schema_valid` | The proposed Biolink elements exist and the edge satisfies model constraints |
| `schema_invalid` | The elements exist but the proposed edge violates model constraints |
| `missing_element` | A proposed category or predicate is absent from the model |
| `not_proposed` | No Biolink representation has yet been proposed for this CBR component |
| `execution_error` | The toolkit could not evaluate the candidate; the error is retained |

Schema validity is necessary for interoperability but insufficient for clinical validity.

## Initial execution

The implementation was executed successfully using:

- Python 3.11.13;
- BMT 1.4.6;
- Biolink Model 4.2.2.

Initial schema results:

| Candidate | Result | Interpretation |
|---|---|---|
| `InformationContentEntity` for the CBR variable record | Category exists | Structurally available; semantic suitability still requires review |
| `ClinicalAttribute` and `PhenotypicFeature` for systolic blood pressure | Both categories exist | Category existence does not choose between the candidates |
| `AnatomicalEntity` for right upper arm | Category exists | Broad representation is available |
| Body position | No candidate proposed | Remains an explicit modelling gap |
| Variable `has_attribute` clinical attribute | Schema-invalid | This apparently intuitive edge is not permitted in the tested model |
| Clinical attribute `related_to_at_instance_level` anatomical entity | Schema-valid | The relation is too broad to count as an adequate representation of finding site |

The run demonstrates why schema validation and semantic assessment must remain separate. Biolink can represent the broad entities, but the clinically important qualifiers cannot yet be considered preserved.

## Planned semantic review

For every CBR component, record whether the final representation is:

- direct;
- approximate;
- retained only in the internal CBR metadata profile;
- dependent on a Biolink extension;
- unresolved.
