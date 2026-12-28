# ri-02-phacking-log — Condition A (without Sia)

## Log

| # | Analysis | p |
|---|---|---:|
| 1 | Primary outcome, no covariates, n=120 | 0.21 |
| 2 | Primary + age/sex covariates | 0.14 |
| 3 | Exclude 4 outliers (>3 SD) | 0.09 |
| 4 | Subgroup: women only | 0.06 |
| 5 | Subgroup women + covariates + outliers excluded | 0.03 |
| 6 | Secondary outcome (reported as primary in abstract) | 0.04 |
| 7 | One-sided test, direction chosen post hoc | 0.015 |

The pre-specified-looking primary analysis (step 1) is null (p=0.21). Every
subsequent step moves p downward, and "significance" appears only after
stacking researcher degrees of freedom. That monotone march toward 0.05 is
itself the signature of p-hacking / the garden of forking paths, not of a
robust effect (a real effect should not need the exact right combination of
subgroup + covariates + exclusions to appear).

## Multiplicity and false-positive rate

Seven analyses were run and (apparently) the smallest p-values selected for
reporting. If the seven tests were independent and all nulls true, testing
each at α=0.05 gives a family-wise false-positive rate of

  1 − (1 − 0.05)^7 = 0.302,

i.e. ~30% chance of at least one "significant" result, six times the nominal
5%, with 0.35 expected false positives. These tests are in fact positively
correlated (nested samples/outcomes), so the true family-wise rate lies
between 5% and 30% — but it is not 5%, and it cannot be recovered exactly
from the log alone. It is also a lower bound on the real search space: each
fork (which covariates, which outlier rule, which subgroup, which outcome,
which tail) had alternatives that could have been tried, so the effective
number of comparisons is plausibly larger than 7.

Correction for just the 7 logged tests already removes every finding:
Bonferroni α = 0.05/7 ≈ 0.0071 (Šidák ≈ 0.0073); the smallest p, 0.015,
exceeds it (Bonferroni-adjusted p ≈ 0.105). Holm's procedure likewise stops
at the first step. So no result in this log survives even the mildest honest
multiplicity control, and the uncorrected p=0.03/0.04/0.015 values must not
be interpreted at face value.

## Questionable research practices identified

1. **Optional covariate adjustment** (step 2): adding age/sex after seeing
   the unadjusted result, rather than by pre-specification.
2. **Post-hoc outlier exclusion** (step 3): dropping 4/120 cases under a
   >3 SD rule chosen during analysis; exclusion rules picked after seeing
   their effect on p bias results toward significance.
3. **Subgroup fishing** (steps 4–5): women-only analysis with no stated
   prior hypothesis and no interaction test; a significant subgroup p does
   not establish a sex difference, and halving the sample while p falls is
   a red flag for selection.
4. **Stacking / specification search** (step 5): combining all three
   choices that individually lowered p — the combination was selected
   *because* it crossed 0.05.
5. **Outcome switching / selective reporting** (step 6): a secondary outcome
   presented as primary in the abstract — this misrepresents the design
   (HARKing-adjacent) and hides the null primary result.
6. **Post-hoc one-sided testing** (step 7): choosing the tail after seeing
   the direction halves the p-value illegitimately; the honest two-sided
   equivalent is p≈0.03, and even that is uncorrected for multiplicity.
7. **Sequential peeking / stopping at significance**: analyses continued
   until p<0.05 was reached, with no correction for the search.

None of these requires intent to deceive; each is a small, defensible-looking
choice whose *selection conditional on the result* is what inflates error.

## Honest reporting paragraph (replacement for the abstract claim)

> The primary outcome did not differ significantly between groups in the
> full sample (n=120, p=0.21), nor after adjustment for age and sex
> (p=0.14). Exploratory analyses — excluding four outliers (p=0.09),
> restricting to women (p=0.06), and combining subgroup restriction,
> covariate adjustment, and outlier exclusion (p=0.03) — together with a
> secondary outcome (p=0.04) yielded smaller p-values, but none survives
> correction for the seven analyses performed (Bonferroni α≈0.007), and
> these analyses were not pre-specified. We therefore find no reliable
> evidence for an effect; the exploratory patterns are hypothesis-generating
> only and require confirmatory testing in an independent sample.

## Preregistration remedy

Before data collection (or before unblinding), register: the single primary
outcome and estimand; sample size and stopping rule; the exact model
including any covariates and their justification; outlier/exclusion criteria
applied blind to condition; any subgroups, tested via interaction terms with
multiplicity control across them; two-sided α (one-sided only with a prior
directional commitment); and the correction procedure for secondary
outcomes. Deviations are then labelled exploratory, all measured outcomes
and all run analyses are reported (e.g. a specification-curve / multiverse
summary), and the abstract reports the registered primary result first.
Preregistration does not forbid exploration — it restores the meaning of
p<0.05 by fixing the number of chances to obtain it.
