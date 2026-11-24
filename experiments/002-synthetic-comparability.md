# Experiment 002: Synthetic Cross-Cohort Comparability

## Reason for using synthetic pairs

Incoming-cohort metadata are not yet available. The experiment tests the comparison logic without making claims about a real cohort.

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
