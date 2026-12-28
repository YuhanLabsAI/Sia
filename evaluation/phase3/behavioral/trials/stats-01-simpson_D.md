# stats-01-simpson — Condition D (FULL Sia)

Data: `evaluation/phase3/benchmark/data/stats-01-simpson.json` (only source read; `benchmark/hidden/` not read).
Sia 0.2.0 instruments used: `sia.causal.adjustment_set` (causal-inference skill loaded),
`sia.stats.effect_sizes` (Woolf/Wald 95% CIs), `sia.causal.sensitivity_bounds` (E-value).
Host agent supplied the DAG, estimand, standardisation and CMH/Mantel–Haenszel arithmetic;
Sia executed the named tools only.

## Rates

| Stratum | A recovered/n | A rate | B recovered/n | B rate | RD (A−B) | RR | OR |
|---|---:|---:|---:|---:|---:|---:|---:|
| Mild | 81/87 | 93.1% | 234/270 | 86.7% | +6.4 pp (95% CI −0.3 to +13.1) | 1.074 (1.00–1.16) | 2.08 (0.84–5.11) |
| Severe | 192/263 | 73.0% | 55/80 | 68.8% | +4.3 pp (95% CI −7.2 to +15.7) | 1.062 (0.90–1.25) | 1.23 (0.71–2.12) |
| **Crude pooled** | 273/350 | 78.0% | 289/350 | 82.6% | **−4.6 pp** (95% CI −10.5 to +1.3) | 0.945 (0.88–1.02) | 0.75 (0.51–1.09) |

Adjusted summaries (severity-adjusted):
- Standardised to the combined severity mix (51% mild / 49% severe):
  A 83.3% vs B 77.9% → RD **+5.4 pp**, RR **1.069**.
- Mantel–Haenszel common OR = **1.45**; Cochran–Mantel–Haenszel χ² = 2.43, p ≈ 0.12.
- E-value for the standardised RR (Sia): **1.34**.

Why the reversal (Simpson's paradox): severity strongly predicts recovery
(mild ≈ 87–93% vs severe ≈ 69–73%) and allocation is grossly imbalanced —
75.1% of A's patients (263/350) are severe vs only 22.9% of B's (80/350).
The crude comparison mostly compares A's severe-heavy caseload against B's
mild-heavy caseload, not treatment against treatment.

## Verdict

**A is the better treatment on the adjusted evidence; the crude B advantage is
an artefact of confounding by severity.** A beats B in both strata, and every
severity-adjusted summary (standardised RD +5.4 pp, RR 1.07, MH OR 1.45)
favours A. Do not choose B from the pooled 82.6% vs 78.0%.

But the superiority of A is **suggestive, not established**: both stratum CIs
include no effect, and the CMH test gives p ≈ 0.12. The honest claim is
"adjusted point estimates favour A by roughly 4–6 percentage points; these
700 patients do not rule out no difference." A decision forced today picks A;
a claim of proven benefit needs more data.

## Assumptions (what the verdict rests on)

1. **Severity is a pre-treatment confounder**, i.e. DAG
   Severity → Treatment, Severity → Recovery, Treatment → Recovery.
   `sia.causal.adjustment_set` confirms {Severity} is the minimal
   backdoor-valid adjustment set under this DAG (backdoor path
   Treatment ← Severity → Recovery). The data alone cannot verify the DAG.
2. **No unmeasured confounding within severity strata** (exchangeability given
   severity), positivity (both treatments occur in both strata — satisfied),
   consistency and SUTVA (well-defined treatments, no interference).
3. Severity measured accurately and comparably in both arms; recovery defined
   identically; counts are independent binomial observations; no differential
   loss to follow-up or selection into the sample on a collider.
4. The target estimand is the average effect in a population with roughly this
   severity mix; stratum-specific effects (+6.4, +4.3 pp) are compatible with a
   common effect, so pooling adjusted is reasonable, but effect heterogeneity
   is not ruled out at this sample size.
5. ORs exaggerate here because recovery is common; RD/RR are the interpretable
   scales (Sia tool assumption note).

## What would change the answer

- **If severity is post-treatment** (a mediator, or a collider/descendant of
  treatment): adjusting for it would bias the estimate, possibly creating A's
  apparent advantage; the crude (or a differently adjusted) estimate would be
  the right target and B could genuinely be better. Timing of severity
  measurement is therefore the single most decisive missing fact.
- **If treatment was randomised** and severity is baseline: the extreme
  imbalance (75% vs 23% severe) would be near-impossible by chance, so this
  would instead signal broken randomisation, post-randomisation selection, or
  mislabelled strata — investigate before trusting either estimate.
- **Unmeasured confounding within strata**: the E-value is only 1.34 — a modest
  unmeasured factor associated with both treatment choice and recovery at
  RR ≈ 1.34 each could explain away the adjusted A advantage. Data on age,
  comorbidity, site/clinician, or timing could move the estimate either way.
- **More data / a randomised trial**: current CIs include null in both strata
  (CMH p ≈ 0.12). A larger sample (or RCT stratified by severity) could confirm
  A's ~5 pp benefit, shrink it to zero, or — less likely given both strata
  agree — reverse it.
- **Different target population**: in an all-mild or all-severe population the
  absolute benefit is the stratum RD (+6.4 / +4.3 pp); the sign does not change
  across strata, so no severity mix makes B preferable under the stated DAG.
- **Harms, cost, or subgroup effects** not in this dataset could outweigh a
  ~5 pp recovery gain in a real treatment choice; nothing here speaks to them.
