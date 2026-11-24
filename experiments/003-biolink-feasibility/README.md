# Experiment 003: Biolink Mapping Feasibility

## Research question

Can a real CBR variable and its existing SNOMED/OMOP mappings be represented in Biolink without losing clinically meaningful context?

This experiment evaluates Biolink as an interoperability layer. It does not query ROBOKOP or Translator and does not treat a schema-valid representation as clinically correct.

## Variable sample

The implementation began with `pulse_bp_lying_systolic_right_arm` and was then expanded to six real CBR variables selected to test different modelling problems:

| CBR variable | Type | Main modelling challenge |
|---|---|---|
| `pulse_bp_lying_systolic_right_arm` | Physiological measurement | Posture and anatomical-site qualifiers |
| `HbA1c- Glycated Haemoglobin` | Laboratory measurement | Parallel LOINC, SNOMED and UCUM assertions |
| `gpaq4_work_vigorous_intensity` | Behavioural self-report | Intensity, occupational context and binary answer |
| `body_measurements2_bmi` | Derived measurement | Distinguishing a derived value from its clinical construct |
| `health_questionnaire_3_duraion_diabetes` | Condition-linked duration | Parent mapping omits duration and self-report semantics |
| `EP03BL` | Cognitive assessment score | Separating instrument score, construct and procedure context |

Each input records:

- the CBR variable identifier and description;
- its primary mapped concept;
- its known qualifiers, including body position and anatomical site;
- metadata known to be absent from the source;
- candidate Biolink categories and predicates to test.

Candidate mappings in `input/pulse_bp_lying_systolic_right_arm.json` are hypotheses, not approved mappings. Keeping them in the input makes every modelling choice inspectable and reviewable.

The CBR mapping file contains Athena/OMOP concept IDs. These are retained as provenance but are **not** sent to Biolink as `OMOP:` identifiers. Each concept ID is resolved through Athena `CONCEPT.csv` to its vocabulary-specific `concept_code`, then expressed using the namespace expected by Biolink/Translator. For this pilot:

| Athena concept ID | Athena vocabulary | Vocabulary concept code | Biolink/Translator identifier |
|---:|---|---|---|
| 4152194 | SNOMED | 271649006 | `SNOMEDCT:271649006` |
| 4128771 | SNOMED | 260451007 | `SNOMEDCT:260451007` |
| 4274743 | SNOMED | 368209003 | `SNOMEDCT:368209003` |

The validator checks this resolution explicitly. An Athena vocabulary without a configured Translator namespace is reported as unsupported rather than silently passed through.

## What the program checks

The validator uses the Biolink Model Toolkit to determine whether:

1. each proposed category exists in the pinned Biolink Model;
2. each proposed predicate exists and is a Biolink predicate;
3. each Athena concept has been resolved to a vocabulary-specific biomedical CURIE;
4. the CURIE prefix is listed for the candidate Biolink category;
5. the proposed subject–predicate–object category combination is schema-valid;
6. candidate categories and predicates have relevant ancestors or mappings;
7. a CBR component has no proposed representation and therefore requires an extension or separate internal field.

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

To test the resolved ontology identifiers with Translator Node Normalizer:

```bash
.venv/bin/python experiments/003-biolink-feasibility/run_node_normalizer.py
```

This writes `output/node_normalizer_report.json` and retains the source fixture and component for every submitted CURIE.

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

## Multi-variable execution

The implementation was executed successfully using:

- Python 3.11.13;
- BMT 1.4.6;
- Biolink Model 4.2.2.

Initial schema results:

| Candidate | Result | Interpretation |
|---|---|---|
| `InformationContentEntity` for the CBR variable record | Category exists | Structurally available; semantic suitability still requires review |
| `ClinicalAttribute` and `PhenotypicFeature` for systolic blood pressure | Both categories exist; `SNOMEDCT` is listed for `PhenotypicFeature`, while `ClinicalAttribute` declares no prefix guidance | Category existence alone does not choose between candidates; an empty prefix list is not a rejection of SNOMED CT |
| `AnatomicalEntity` for right upper arm | Category exists; `SNOMEDCT` is not listed among its prefixes | Broad representation exists, but identifier normalization and category suitability require further investigation |
| Body position | No candidate proposed | Remains an explicit modelling gap |
| Variable `has_attribute` clinical attribute | Schema-invalid | This apparently intuitive edge is not permitted in the tested model |
| Clinical attribute `related_to_at_instance_level` anatomical entity | Schema-valid | The relation is too broad to count as an adequate representation of finding site |

This initial result concerned categories and predicates. The corrected implementation additionally tests identifier resolution because Athena concept IDs themselves are not Biolink biomedical identifiers. All three mapped concepts resolve successfully to `SNOMEDCT:` CURIEs. Prefix results distinguish `listed`, `not_listed`, and `no_prefix_guidance`; none of these results invalidate the underlying CBR-to-SNOMED mapping.

The run demonstrates why identifier compatibility, schema validation, and semantic assessment must remain separate. Biolink can represent the broad entities, but the clinically important qualifiers cannot yet be considered preserved.

## Translator Node Normalizer results

Fourteen public ontology CURIEs were submitted to the Translator Node Normalizer. No CBR-local or participant-level data were submitted.

| Input | Result |
|---|---|
| `SNOMEDCT:271649006` — systolic blood pressure | Normalized to `EFO:0006335`; typed as `biolink:PhenotypicFeature` |
| `SNOMEDCT:60621009` — body mass index | Normalized to `EFO:0004340`; typed as `biolink:PhenotypicFeature` |
| `SNOMEDCT:73211009` — diabetes mellitus | Normalized to `MONDO:0005015`; typed as `biolink:Disease` |
| Remaining 11 submitted CURIEs | No normalized node returned by the tested endpoint |

The non-normalized group included the tested HbA1c LOINC and SNOMED identifiers, physical activity, language comprehension, cognitive assessment, anatomical and postural qualifiers, procedure context, intensity/context qualifiers and the UCUM unit.

Node Normalizer coverage is not a test of whether the CBR mappings are clinically correct. It tests whether Translator's current normalization layer can recognize and canonicalize the submitted identifiers.

## Variable-level coverage assessment

| Variable | Core concept recognized by Node Normalizer | Context preserved by tested Biolink representation | Feasibility assessment |
|---|---|---|---|
| Systolic blood pressure | Yes | No: posture and site unresolved | Useful for broad discovery only |
| HbA1c | No for tested LOINC and SNOMED CURIEs | No | Requires alternative identifier investigation before Translator use |
| Vigorous occupational physical activity | No | No: intensity and occupational context unresolved | Not currently supported by tested route |
| BMI | Yes | Partly: derived-measure provenance remains internal | Useful for broad discovery only |
| Diabetes duration | Diabetes recognized | No: duration and self-report are absent from the parent mapping | Condition discovery only; unsafe as a full variable representation |
| Language-comprehension score | No | No: score and assessment context unresolved | Not currently supported by tested route |

## Feasibility verdict

Biolink is feasible as a **selective external discovery adapter**, not as a replacement for CBR's internal semantic metadata model. It provides useful normalization for some high-level clinical concepts, but coverage is uneven and clinically meaningful variable context is frequently lost.

CBR should therefore:

1. retain Athena IDs, SNOMED/LOINC/UCUM codes, qualifiers and collection metadata internally;
2. expose a Biolink/TRAPI representation only when a concept and relationship can be translated defensibly;
3. record normalization failure and qualifier loss explicitly;
4. never interpret schema validity or Node Normalizer coverage as clinical validation;
5. proceed to live Translator queries using the three successfully normalized concepts, while keeping unsupported variables as negative controls.

## Planned semantic review

For every CBR component, record whether the final representation is:

- direct;
- approximate;
- retained only in the internal CBR metadata profile;
- dependent on a Biolink extension;
- unresolved.
