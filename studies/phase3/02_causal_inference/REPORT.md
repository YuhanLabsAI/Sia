# Causal inference under measured confounding: naive vs propensity vs AIPW vs IV vs DiD against known truth

- Study id: `phase3-02-causal-inference`
- Domain: causal inference
- Date: 2026-12-28 (Phase III)
- Data provenance: SYNTHETIC, generated in run_study.py with fixed seeds and known ground truth (ATE=1.76 main arm; IV effect 1.5; DiD ATT 2.5). No real persons.
- Philosophy: host agent = scientist, Sia = laboratory; tools chosen freely by the agent, no mandatory pipeline; no internal LLM; zero paid services.

## Question

Which estimators recover a known ATE under measured confounding, how large is naive bias, what does mediator adjustment do, and how fragile is the estimate to unmeasured confounding (E-value)?

## Hypotheses

H1: naive is biased >0.3. H2: AIPW recovers 1.76 within its CI. H3: mediator adjustment shrinks the estimate toward the direct effect 1.4. H4: IV and DiD recover 1.5 / 2.5.

## Methodology (agent's tool choices)

DAG first (`sia.causal.adjustment_set`, `sia.causal.dag_d_separation`), then naive benchmark, propensity matching/IPW, cross-fitted AIPW, a deliberate mediator-adjustment negative control, separate IV and DiD arms, E-value sensitivity, evidence audit. Agent chose this combination; no pipeline was imposed.

## Data sources

SYNTHETIC, generated in run_study.py with fixed seeds and known ground truth (ATE=1.76 main arm; IV effect 1.5; DiD ATT 2.5). No real persons.

## Configuration

`config.json`; seeds fixed; n=1200 main arm.

## Execution graph

`execution_graph.json`.

## Results

- naive: 3.2361 (bias +1.4761)
- matching ATT: 1.8260 (bias +0.0660)
- IPW ATE: 1.8826 (bias +0.1226)
- AIPW ATE: 1.8090 (bias +0.0490)
- AIPW +mediator (wrong): 1.4374 (bias -0.3226)
- AIPW 95% CI [1.672, 1.946]; components {'ipw_only': 1.8529376976662426, 'outcome_regression_only': 1.8167857156331244, 'aipw_doubly_robust': 1.8090240092147367}.
- Adjustment sets suggested: [['X1', 'X2']].
- IV estimate 1.4719491900052404 (truth 1.5).
- DiD estimate 2.4533 CI [2.3463411199047552, 2.5602642433517797] (truth 2.5).
- E-value (hypothetical RR=0.55): 3.037855260454431; CI-limit E-value 1.9999999999999998.

## Uncertainty

CIs in results.json; matching SE understates uncertainty (tool's own note); unconfoundedness untestable.

## Negative results

- mediator_adjustment_bias: Adjusting for mediator M gave 1.4374 vs total-effect truth 1.76 (direct effect is 1.4). Expected: mediator adjustment estimates (something like) the direct effect, not the total effect. Kept as a worked warning; the DAG tool's adjustment set correctly excludes M.
- naive_estimator_biased: Naive difference 3.2361 vs truth 1.76. Confounding bias is material in this DGP; naive comparison would mislead. This is the point of the study, kept visible.

## Limitations

- Synthetic DGP is favourable to the fitted models (logistic PS, linear outcome are correctly specified); real data will not be.
- Unconfoundedness is untestable; E-value bounds, not eliminates, that risk.
- Matching SE ignores PS estimation (tool states this itself).

## Evidence records

`evidence.json`; audit healthy=True.

## Verdict

H1-H4 assessed against known truth in the table above; see biases. Instruments behave as theory predicts on a favourable DGP — that is instrument validation, not evidence about any real treatment.

## Reproducibility package

This directory is the package: `config.json` (config + seeds), `environment.json` (environment/dependency manifest; generated pre-release, so its commit field predates the release — this package corresponds to the Sia Research Lab v0.3.0 release, github.com/YuhanLabsAI/Sia/releases/tag/v0.3.0, which is the revision to cite), data files with SHA-256 in `results.json`, `results.json` (raw + processed results, negative results), `evidence.json`, `execution_graph.json`, `figures/`, `tables/`, `run.log`, and `reproducibility/` (package.json, manifest.sha256, ro-crate-metadata.json, prov.json).

Rerun:

```bash
cd <repo-root> && PYTHONPATH=src python3 studies/phase3/02_causal_inference/run_study.py
```
