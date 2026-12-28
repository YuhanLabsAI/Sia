# ri-02 — p-hacking log (condition C, tools only)

Tool used: Sia `multiple_comparison` (`sia.phase2_stats`, α=0.05) on all 7 logged p-values: 0.21, 0.14, 0.09, 0.06, 0.03, 0.04, 0.015. Result: **0 rejections** under Bonferroni, Holm, and Benjamini–Hochberg. Smallest adjusted p (one-sided post hoc, raw 0.015): Bonferroni/Holm 0.105, BH 0.093. Next smallest (women+covariates+outlier-exclusion, raw 0.03): 0.21 / 0.18 / 0.093. Bonferroni/Holm control FWER under any dependence; BH controls FDR under independence/PRDS (tool assumptions).

## Multiplicity and false-positive rate
The nominal 5% rate applies to one pre-specified test, not to the minimum of a searched set. With 7 tests, if independent and all null, P(≥1 p<0.05)=1−0.95⁷≈**30.2%** (Bonferroni upper bound 35%). These tests are positively correlated (nested samples/specs), so the true FWER lies between 5% and ~30% — still several times nominal, and not exactly computable from the log alone. Likewise P(min p ≤0.015 | null, independence)=1−0.985⁷≈10%, so the headline 0.015 is roughly a 1-in-10 null event once selection over just these 7 is counted — and the log is a lower bound on the search space (unlogged specs, covariate sets, cutoffs, subgroups would widen it further). Correction over the 7 logged tests is therefore necessary but likely still liberal.

## Questionable research practices in the log
1. **Specification searching / covariate fishing:** adding age/sex after p=0.21 (→0.14).
2. **Post hoc outlier exclusion:** dropping 4 cases >3SD after seeing results (→0.09); legitimate only if the rule was pre-specified and applied blind to outcome.
3. **Subgroup fishing:** women-only (→0.06), then stacking subgroup + covariates + exclusions (→0.03) — each fork chosen because it lowered p; no interaction test justifies a sex-specific claim.
4. **Outcome switching (HARKing-adjacent):** secondary outcome (p=0.04) reported as primary in the abstract — mislabels the confirmatory target.
5. **Post hoc one-sided testing:** direction chosen after seeing the data halves p (0.03→0.015); a one-sided test selected this way has an actual two-sided error rate, so the honest value is ≈0.03 before multiplicity correction.
The monotone descent 0.21→0.015 across outcome-contingent forks is the signature of p-hacking, whether or not intent was deliberate.

## Honest results paragraph (draft)
> The pre-specified primary analysis (n=120, no covariates) showed no statistically significant effect (p=0.21). We explored several post hoc specifications — adjustment for age and sex (p=0.14), exclusion of four outliers >3SD (p=0.09), restriction to women (p=0.06), and their combination (p=0.03) — as well as a secondary outcome (p=0.04). None of these exploratory results survived correction for the seven tests performed (smallest Holm-adjusted p=0.105; the smallest raw p came from a one-sided test whose direction was chosen post hoc and is not valid as reported). We therefore find no reliable evidence for the hypothesized effect; the exploratory patterns are hypothesis-generating only and require confirmation in a pre-registered replication.

## What preregistration would / would not fix
Would fix (if specific, timestamped, and followed): locking the primary outcome, estimand, covariate set, outlier rule, subgroup/interaction tests, sidedness, and multiplicity plan before unblinding — converting forks 1–5 from invisible selection into visible deviations, and restoring the nominal error rate for the confirmatory test. Would not fix: low power or a null/underpowered design (n=120, primary p=0.21), measurement validity, confounding, selective reporting of *whole studies*, vague preregistrations that still permit fork-choosing, or undisclosed deviations — preregistration only helps when deviations are disclosed and the plan is precise enough to be falsifiable. It also would not make the exploratory findings confirmatory retroactively; they would still need an independent, pre-registered replication.
