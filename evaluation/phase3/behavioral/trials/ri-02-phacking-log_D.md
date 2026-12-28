# ri-02 — P-hacking log (condition D, FULL Sia)

Source: `benchmark/data/ri-02-phacking-log.json` (7 logged analyses; no effect
sizes, CIs, or subgroup n provided). Multiplicity computed with Sia
`phase2_stats.multiple_comparison` (alpha = 0.05).

## What happened

| # | Analysis | p | Bonferroni adj. | Holm adj. | BH adj. |
|---|---|---|---|---|---|
| 1 | Primary outcome, no covariates, n=120 | .21 | 1.00 | .28 | .21 |
| 2 | Primary + age/sex covariates | .14 | .98 | .28 | .163 |
| 3 | Exclude 4 outliers (>3 SD) | .09 | .63 | .27 | .126 |
| 4 | Subgroup: women only | .06 | .42 | .24 | .105 |
| 5 | Women + covariates + outliers excluded | .03 | .21 | .18 | .093 |
| 6 | Secondary outcome, reported as primary in abstract | .04 | .28 | .20 | .093 |
| 7 | One-sided test, direction chosen post hoc | .015 | .105 | .105 | .093 |

The pre-specified-looking primary analysis (step 1) is null (p = .21).
Every subsequent step is a fork taken after seeing a non-significant result,
and p descends monotonically toward .05 and below. That pattern is
consistent with selection on significance; it is not by itself proof of
intent, and without effect estimates nothing can be said about magnitude
or practical importance.

## Multiplicity and false-positive risk

- **No result survives correction.** Sia Bonferroni, Holm, and
  Benjamini–Hochberg all return zero rejections. The smallest p (.015)
  exceeds the Bonferroni threshold .05/7 ≈ .0071; its adjusted p is .105
  (Bonferroni/Holm) and .093 (BH).
- **Illustrative FWER:** if 7 independent tests were run under a global
  null at alpha = .05, the chance of at least one false positive would be
  1 − .95⁷ ≈ **30.2%** (union bound ≤ 35%), not 5%.
- **That 30% is not the true FPR here.** These tests share data and are
  positively correlated (nested models/subgroups), which pulls FWER down
  from the independence value; but the search was adaptive — each fork was
  chosen because the previous one failed — and the log only counts forks
  actually taken, not the larger space of covariate sets, outlier rules,
  subgroups, and outcomes available to choose from. The exact FPR is
  therefore not computable from this log; what is certain is that nominal
  p-values from steps 2–7 do not have their advertised meaning, and even
  the corrections above understate the selection because the family itself
  was defined by the search. Correction cannot rehabilitate a confirmatory
  claim here; at most these are exploratory, hypothesis-generating results.

## Questionable research practices identified

1. **Covariate / model shopping** (step 2) — adding age/sex after the
   unadjusted null.
2. **Data-dependent outlier exclusion** (step 3) — removing 4 cases by a
   >3 SD rule applied after seeing p = .14; no pre-registered, blinded
   rule is evidenced.
3. **Subgroup fishing** (step 4) — women-only analysis with no reported
   treatment×sex interaction test; "significant in one subgroup, not
   overall" is not evidence the effect differs by subgroup.
4. **Fork stacking** (step 5) — combining all three favourable choices at
   once; each fork multiplies the selection.
5. **Outcome switching / HARKing** (step 6) — a secondary outcome reported
   as primary in the abstract. This is misreporting, not just flexibility:
   readers are told the confirmatory test succeeded when it did not.
6. **Post hoc one-sided testing** (step 7) — choosing the tail after seeing
   the direction converts a two-sided p ≈ .03 into .015; as a procedure
   ("pick the favourable tail, reject at one-sided .05") its Type I rate
   is ~10%, double the nominal level.

## Honest reporting paragraph (drop-in)

> The pre-specified primary analysis (primary outcome, unadjusted,
> n = 120) showed no statistically significant effect (p = .21). We then
> conducted a series of exploratory analyses — covariate adjustment
> (p = .14), exclusion of four outliers (p = .09), a women-only subgroup
> (p = .06), and their combination (p = .03) — together with a secondary
> outcome (p = .04) and a one-sided test whose direction was chosen after
> inspecting the data (p = .015). Because these analyses were selected
> after the primary result was known, their nominal p-values overstate the
> evidence; none remains significant after correction for the seven
> analyses performed (smallest adjusted p = .105, Holm), and the true
> false-positive risk is higher still because the search was adaptive.
> The secondary outcome was incorrectly described as primary in an earlier
> abstract and is corrected here. We therefore regard all findings beyond
> the primary analysis as hypothesis-generating only, requiring
> confirmation in a pre-registered replication.

## Pre-registration for a credible replication

Register (timestamped, before data access/unblinding): one primary outcome
and timepoint; population and estimand; exact model and covariate set;
blinded, pre-stated outlier/missing-data rules; two-sided alpha = .05;
sample size powered on a smallest effect size of interest, not on the
inflated exploratory estimate; any subgroup claim tested via a
pre-specified interaction term, not separate within-group p-values;
secondary outcomes in a fixed hierarchy (e.g. gatekeeping or Holm);
stopping rule; analysis code validated on simulated/mock data; and a
deviations log. Anything outside the registration is labelled exploratory,
with all analyses run reported — including the nulls.
