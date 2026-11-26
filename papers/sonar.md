# SONAR

**Paper:** Robust Automated Harmonization of Heterogeneous Data Through Ensemble Machine Learning: Algorithm Development and Validation Study
**Source:** https://pmc.ncbi.nlm.nih.gov/articles/PMC11778729/
**Year:** 2025
**Review status:** Targeted initial review; full two-pass analysis pending
**Provisional disposition:** Use as an algorithmic comparator, not as the current CBR workflow

## Why it was selected

SONAR is a recent cross-cohort variable-harmonisation method evaluated using three NIH cohorts: the Cardiovascular Health Study, the Multi-Ethnic Study of Atherosclerosis, and the Women’s Health Initiative.

It is particularly relevant to the question raised during Experiment 002: what information do participant-level value distributions contribute beyond metadata?

## Descriptive reconstruction

SONAR combines two information sources:

- semantic representations learned from variable names and descriptions; and
- distribution-derived representations learned from participant-level continuous values.

The representations are combined and refined using manually curated gold-standard variable matches. Candidate matches are ranked using pairwise similarity, and performance is evaluated for intra- and inter-cohort harmonisation.

## CBR translation

SONAR uses distributions to improve **variable-match prediction**, particularly when textual descriptions alone are ambiguous. This differs from asking whether two already-identified corresponding variables can safely be pooled.

For CBR, SONAR is therefore most relevant as a future benchmark for candidate correspondence:

```text
Which incoming variable probably corresponds to which CBR construct?
```

It is not by itself an explanation or governance framework for:

- why the match is clinically defensible;
- which semantic qualifier differs;
- which transformation should be executed;
- whether the decision was clinician approved; or
- whether a particular research analysis is appropriate.

## Constraints for CBR

- The approach needs participant-level continuous values.
- CBR may not have permission to centralise those values.
- Questionnaire, categorical, imaging, omics, and highly structured clinical variables may require different representations.
- Supervised refinement depends on high-quality curated matches.
- Similarity scores do not replace assertion-level provenance.

## CBR takeaway

Distributional learning may be useful later as an additional proposal signal for difficult cross-cohort mappings. It should remain separate from the deterministic metadata comparison and human decision record.

## Questions for the full review

- How much improvement came specifically from distributions over semantic baselines?
- How robust was the method to cohort-specific sampling differences?
- Were units and visit/timepoint differences normalised before distribution learning?
- How were false-positive matches characterised?
- Could privacy-preserving summaries substitute for central participant-level access?
