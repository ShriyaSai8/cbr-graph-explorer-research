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

Metadata can identify compatibility conditions and required transformations. The strongest useful output is a **pre-statistical compatibility screen**: the variables appear to represent the same or related constructs, subject to recorded transformations, qualifications, or expert review.

Differences in participant age, recruitment, or observed distributions do not automatically make two variables semantically incompatible. Researchers can often model those cohort differences explicitly. Consequently, Experiment 002 should not attempt to reject harmonisation merely because cohorts have different distributions.

Participant-level values or approved aggregate summaries remain useful later for transformation quality assurance—for example, detecting an incorrect unit conversion, invalid category code, impossible range, or unexpected missing-value treatment. That is distinct from using distributions as a universal gate for whether two variables may be jointly analysed.

## Boundary

```text
Metadata-level question:
Are these variables potentially compatible?

Research-design question:
How should the harmonised variables be used for this particular analysis?
```

The second question belongs to the researcher and may require participant-level data or approved aggregate evidence. It is not an automatic decision for the Graph Explorer.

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
- Metadata cannot reveal actual missingness, outliers, participant overlap, correlations, transformation failures, or observed device effects.
- “Potentially compatible” must not be displayed as “safe to pool”.

## Literature context added 2026-11-26

The 2024 `psHarmonize` paper describes a closely related stage as **pre-statistical data harmonisation**. Across sixteen dementia-risk cohorts, the authors defined common variables, recorded source-to-target mappings and transformations in a human-readable harmonisation sheet, and retained decision notes. Descriptive summaries were then used to check the result of transformations.

This supports the structure of Experiment 002 but also sharpens its boundary:

- semantic and procedural metadata establish candidate correspondence;
- deterministic rules document conversions and category recoding;
- human reviewers approve consequential choices;
- data summaries validate execution rather than automatically determine conceptual equivalence.

SONAR provides a contrasting approach: it uses both variable descriptions and participant-level distributions to predict variable matches. This is relevant as a future matching baseline, but it solves a different problem from the deterministic explanation contract tested here.

## Decision impact

CBR should model harmonisation as a staged assessment. Metadata can support early compatibility screening and explain why review is required. Empirical harmonisation remains a separate, access-controlled process.

## Next step

Repeat the experiment when an incoming cohort’s variable metadata become available. Until then, use the synthetic cases to define and review the comparison vocabulary and output contract.
