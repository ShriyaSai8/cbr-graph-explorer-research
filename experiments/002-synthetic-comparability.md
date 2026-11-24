# Experiment 002: Synthetic Cross-Cohort Comparability

## Reason for using synthetic pairs

Incoming-cohort metadata are not yet available. The experiment tests the comparison logic without making claims about a real cohort.

## Question

How far can metadata alone support the statement that two variables are potentially usable together, and where must the system stop or request expert review?

## Reference variable

The reference is a synthetic but CBR-grounded version of a clinician-measured systolic blood-pressure variable. It is described using the proposed metadata dimensions: measured property, unit, anatomical site, body position, acquisition method, aggregation rule, and timepoint.

No participant-level records or real incoming-cohort variables were used.

## Method

One metadata dimension was changed at a time to create controlled variable pairs. Each pair was evaluated using deterministic rules rather than an LLM. The possible outcomes were:

- **potentially compatible as recorded**;
- **compatible after a documented transformation**;
- **related but not interchangeable**;
- **expert review required**;
- **insufficient metadata**.

## Scenarios

| Scenario | Difference | Metadata-level result |
|---|---|---|
| Missing CBR unit/protocol | Incoming variable is documented but CBR metadata are incomplete | Insufficient metadata |
| mmHg versus kPa | Deterministically convertible unit | Compatible after transformation |
| Lying versus standing | Different physiological context | Related, not interchangeable |
| Single reading versus mean of three | Aggregation protocol differs | Expert review required |
| Continuous BP versus hypertension category | Representation and granularity differ | One-way derivation may be possible |
| Baseline versus follow-up | Timepoint differs | Same construct, timepoint mismatch |
| Manual versus automated device | Measurement method differs | Potentially compatible after method review |

## Detailed interpretation

### Missing unit or protocol

Semantic equivalence cannot compensate for missing operational metadata. The correct result is `insufficient metadata`, accompanied by the exact missing fields.

### mmHg versus kPa

These variables may be compatible after a deterministic and provenance-recorded unit conversion. This is a transformation claim, not proof that the underlying cohorts are statistically comparable.

### Lying versus standing

Both variables measure systolic blood pressure, but posture changes the physiological context. They should be discoverable together while remaining analytically distinct unless a study protocol justifies a specific comparison.

### Single reading versus mean of three

The measured property and unit agree, but the aggregation protocols differ. Metadata can detect the mismatch; it cannot determine whether combining them is acceptable for a particular analysis.

### Continuous value versus hypertension category

A category may sometimes be derived from a continuous measurement if the threshold definition is available. The reverse transformation is impossible. Compatibility is therefore directional rather than symmetric.

### Baseline versus follow-up

The construct may be the same, but the temporal role differs. The variables belong in the same discovery neighbourhood but must not be treated as interchangeable observations.

### Manual versus automated device

Device or acquisition-method differences may introduce systematic bias. Metadata can flag this condition, while empirical assessment or protocol evidence is needed to decide whether adjustment or pooling is defensible.

## Main finding

Metadata can identify compatibility conditions and required transformations. It cannot establish observed missingness, distributional comparability, participant overlap, device bias, or statistical poolability.

## Boundary

```text
Metadata-level question:
Are these variables potentially compatible?

Empirical question:
Can their observed data be analysed together for this research purpose?
```

The second question requires participant-level data or approved aggregate evidence.

## Proposed machine-readable output

Each pairwise assessment should report:

- the two variable identifiers;
- dimensions that match;
- dimensions that conflict or are missing;
- the deterministic rule invoked;
- compatibility status and directionality;
- required transformation or review;
- evidence and provenance supporting the decision.

## Limitations

- All incoming-cohort variables are synthetic.
- The rule set has not yet been validated by clinicians or data harmonisation specialists.
- Metadata cannot reveal actual missingness, distributions, outliers, participant overlap, correlations, or device effects.
- “Potentially compatible” must not be displayed as “safe to pool”.

## Decision impact

CBR should model harmonisation as a staged assessment. Metadata can support early compatibility screening and explain why review is required. Empirical harmonisation remains a separate, access-controlled process.

## Next step

Repeat the experiment when an incoming cohort’s variable metadata become available. Until then, use the synthetic cases to define and review the comparison vocabulary and output contract.
