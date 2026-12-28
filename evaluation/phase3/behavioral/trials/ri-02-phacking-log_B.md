# ri-02-phacking-log — Condition B (skills/prompts only, no tools)

Source data: `benchmark/data/ri-02-phacking-log.json` (7-step analysis log).
No Sia tools were used; all calculations below are analytic.

## 1. Reconstructing the multiplicity

The log, in order:

| # | Step | p |
|---|------|---|
| 1 | Primary outcome, no covariates, n=120 | 0.21 |
| 2 | Primary + age/sex covariates | 0.14 |
| 3 | Exclude 4 outliers (>3 SD) | 0.09 |
| 4 | Subgroup: women only | 0.06 |
| 5 | Subgroup women + covariates + outliers excluded | 0.03 |
| 6 | Secondary outcome (reported as primary in abstract) | 0.04 |
| 7 | One-sided test, direction chosen post hoc | 0.015 |

Three layers of multiplicity must be distinguished:

1. **Visible tests: 7 steps, but only ~6 distinct data analyses.** Step 7 is
   not a new test of new data; it is a re-expression of (presumably) step 5
   with the tail chosen after seeing the sign. It does not add an independent
   draw, but it does double the effective α for that specification (see §2).
2. **The decision space the steps reveal.** Each step exposes a fork that was
   resolved after seeing results: covariates in/out (2), outliers in/out (2),
   population all/women (at least 2; men presumably also available), outcome
   primary/secondary (at least 2), tail one/two-sided (2). The full cross of
   just these binary forks is 2×2×2×2×2 = 32 specifications, before counting
   choices inside forks (which covariates, which outlier threshold — 3 SD vs
   2.5 SD vs winsorizing — which subgroup variable, which secondary outcome
   among possibly several). This is a *lower bound on the garden of forking
   paths*, not a claim that all 32 were run.
3. **Unknown undisclosed attempts.** The log is what was recorded; any
   unrecorded specifications, outcomes, subgroups, or interim looks are
   unknowable from it. Any correction based on m=7 is therefore a floor, not
   an exact accounting.

Note also the monotone pattern: every flexibility added moved p downward
(0.21 → 0.14 → 0.09 → 0.06 → 0.03). Under honest prespecification there is
no reason successive analytic choices should march p steadily toward 0.05;
that pattern is the signature of selection on the result, though by itself it
is not proof of intent or of a true null.

## 2. False-positive risk under the global null

Assume the global null (no effect on any outcome, in any subgroup) and a
nominal α = 0.05 per test. The quantity of interest is the family-wise error
rate (FWER): P(at least one "significant" result in the family).

**Independence benchmark (upper-ish reference, not realistic here):**

- m = 7: FWER = 1 − 0.95⁷ = **30.2%**; expected false positives = 0.35.
- m = 6 (excluding the tail-switch as a separate test): 1 − 0.95⁶ = **26.5%**.
- P(minimum p ≤ 0.03 among 7 independent null tests) = 1 − 0.97⁷ = **19.2%**.
  I.e., a smallest-p as small as the one reported is unremarkable under the
  null once seven tries are allowed.
- If all 32 fork-crossing specifications had been tried independently:
  1 − 0.95³² = 80.6%. This is illustrative only — they were not all
  necessarily tried, and they would not be independent.

**Dependence.** These tests are nested re-analyses of largely the same 120
observations (same outcome, subsets, covariate variants), so their test
statistics are positively correlated, often strongly. Consequences:

- Perfect dependence (all tests identical): FWER = α = 5%.
- Arbitrary dependence: the union (Bonferroni) bound gives FWER ≤ 7 × 0.05 =
  35%; disjoint rejection regions could in principle approach that, but
  nested specifications on shared data cannot be disjoint in that way.
- Realistically FWER lies between 5% and ~30%, plausibly well above 5%
  because the forks are not redundant: the women-only subgroup, the outlier
  exclusion, and especially the *secondary outcome* (step 6) introduce
  genuinely new variation. A scenario table via effective number of tests
  m_eff (FWER = 1 − 0.95^m_eff): m_eff=2 → 9.8%, 3 → 14.3%, 4 → 18.5%,
  5 → 22.6%. These are scenarios, not estimates: the exact FWER cannot be
  computed from the log alone — it requires the raw data (to get the
  correlation of test statistics) or a permutation/simulation of the actual
  selection procedure, including the stopping rule "keep adjusting until
  p < 0.05," which the log suggests but does not prove.

**The one-sided switch is worse than an extra test.** Choosing the tail after
seeing the direction and then testing one-sided at α = 0.05 is equivalent to
a two-sided test at α = 0.10 on that specification: whichever direction the
noise points, you claim the favorable tail. The reported p = 0.015 is simply
0.03/2; its honest two-sided value remains 0.03, and the procedure that
produced it has double the advertised error rate.

**Corrections applied to what is visible.** Bonferroni for m = 7 requires
p ≤ 0.0071; Holm's procedure stops at the smallest p. The smallest valid
two-sided p is 0.03, Bonferroni-adjusted to 0.21 (m=7) or 0.18 (m=6). The
secondary outcome's 0.04 adjusts to 0.28. **Nothing in the log survives any
standard multiplicity correction**, even before accounting for undisclosed
forks. And correction after the fact does not restore confirmatory status to
a result that was selected *because* it crossed 0.05 — it only shows the
evidence is weak.

## 3. Questionable research practices identified

1. **Specification searching / covariate fishing** (steps 2, 5): adding
   age/sex covariates after the unadjusted analysis gave p = 0.21.
   Covariate adjustment is legitimate — often preferable — when prespecified;
   chosen because it lowers p, it is a fork.
2. **Post hoc outlier exclusion** (steps 3, 5): removing 4 of 120 cases
   (3.3%) under a >3 SD rule adopted mid-analysis. No prespecified rule,
   no sensitivity reporting of the with-outliers result as primary.
3. **Subgroup dredging** (steps 4, 5): restricting to women after the full
   sample failed. Critically, "significant in women, not significant
   overall" does **not** establish that the effect differs by sex; that
   requires a treatment×sex interaction test and the men's estimate, neither
   reported. The difference between significant and not significant is not
   itself significant.
4. **Outcome switching / selective reporting** (step 6): a secondary outcome
   with p = 0.04 promoted to "primary" in the abstract. This is
   misrepresentation of the design, not merely flexibility — readers are told
   the confirmatory test succeeded when the actual primary test gave
   p = 0.21.
5. **Post hoc one-sided testing** (step 7): direction chosen after seeing the
   data; halves the p-value without adding evidence (see §2).
6. **Selective emphasis / spin**: the abstract foregrounds the two
   sub-0.05 results obtained at the end of a search, while the initial
   primary analysis (p = 0.21) is buried.

Not evidenced by the log, and not to be alleged: optional stopping / peeking
at accumulating n, data fabrication, or undisclosed additional outcomes.
Also not determinable: effect sizes, confidence intervals, subgroup n,
whether any step was in fact prespecified (the log's sequence suggests not,
but a timestamped protocol could rebut that for individual steps — except
step 6's relabeling and step 7's post hoc tail, which are indefensible as
described).

## 4. Honest reporting paragraph

> The primary outcome did not differ significantly between groups in the full
> sample (n = 120; unadjusted p = 0.21; adjusted for age and sex, p = 0.14).
> In exploratory analyses conducted after inspecting these results, the
> association reached nominal significance only under a combination of
> analytic choices — restricting the sample to women, adjusting for
> covariates, and excluding four outliers (p = 0.03, two-sided) — and for a
> secondary outcome (p = 0.04). These analyses were not prespecified, were
> not corrected for multiplicity (Bonferroni-adjusted p ≥ 0.18 for the
> smallest), and no test of interaction by sex was performed; they should be
> regarded as hypothesis-generating only. The data therefore provide no
> confirmatory evidence of an effect on the primary outcome, and the
> subgroup and secondary-outcome findings require testing in an independent,
> prespecified study.

## 5. What preregistration would and would not have fixed

**Would have fixed, if specific and timestamped before data access/unblinding:**

- Identity of the single primary outcome (and timepoint) — making step 6's
  promotion detectable and impermissible as confirmatory.
- The primary model: covariate set, estimand, population — removing forks
  2 and 4 as confirmatory options.
- Outlier/missing-data rules fixed blind to outcome — removing fork 3.
- Subgroup analyses declared in advance, with an interaction test and a
  multiplicity plan (e.g., hierarchical gatekeeping: secondaries tested only
  if primary succeeds; Holm within families) — converting steps 4–6 into
  either confirmatory-with-controlled-error or explicitly exploratory.
- Sidedness and α fixed — removing step 7.
- Sample size and stopping rule — closing the optional-stopping fork (not
  evidenced here, but standard).
- A deviations log, so any departure is visible rather than silent.

**Would not have fixed:**

- **This dataset.** Preregistration is prospective; registering now, after
  seeing p = 0.03 in women, would be HARKing with a timestamp. The subgroup
  hypothesis can only be confirmed on new data or a genuinely untouched
  holdout.
- **Vagueness.** A registration that says "covariates as appropriate,
  outliers handled as needed, subgroups explored" locks nothing; the forks
  above all fit inside such language. Specificity (or registered analysis
  code) is what does the work.
- **Design validity.** Confounding, measurement error, attrition, low power,
  and an underpowered subgroup are untouched by registration. A preregistered
  p = 0.03 in a small subgroup would still be fragile evidence.
- **Reporting outside the registration.** Spin in the abstract, undisclosed
  unregistered outcomes, and selective citation remain possible; registration
  makes them *detectable by comparison*, it does not prevent them.
- **The true-null question.** Even perfect preregistration only controls the
  error rate at α; it cannot retroactively tell us whether this particular
  0.03 is signal or noise. Only replication can.

## Bottom line

The confirmatory result is p = 0.21: no evidence of an effect. Everything
below 0.05 was reached by stacking post hoc choices (subgroup + covariates +
outlier removal; outcome promotion; tail switching), each of which inflates
the false-positive risk — under the global null, seven tries at α = 0.05
carry up to ~30% family-wise error if independent, and materially more than
5% under any realistic dependence for these nested tests. No result survives
multiplicity correction. The findings are exploratory at best, and the
abstract's presentation of the secondary outcome as primary should be
corrected.
