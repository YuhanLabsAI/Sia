# Scientific ML: physics-informed features for pendulum period, with sealed final evaluation

- Study id: `phase3-06-scientific-ml`
- Domain: scientific machine learning
- Date: 2026-12-28 (Phase III)
- Data provenance: SYNTHETIC from T=2*pi*sqrt(L/9.81) + N(0,0.02), L~U(0.2,2.0) m, mass~U(0.1,5) kg (irrelevant), n=400, seed 20261228. Dev 300 / final 100.
- Philosophy: host agent = scientist, Sia = laboratory; tools chosen freely by the agent, no mandatory pipeline; no internal LLM; zero paid services.

## Question

Does sqrt(L) physics feature beat raw features for pendulum period prediction, is irrelevant mass ignored, and does the winner hold sealed?

## Hypotheses

H1: physics feature CV RMSE near noise floor 0.02, raw features much worse. H2: mass coefficient ~0. H3: sealed final confirms H1.

## Methodology (agent's tool choices)

Seal final first; 5-fold CV per feature set with Sia ridge instrument; host OLS for interpretable coefficients; sealed final evaluation vs raw baseline with paired bootstrap; calibration check; ablation of mass/physics; random_forest probe documenting instrument limits.

## Data sources

SYNTHETIC from T=2*pi*sqrt(L/9.81) + N(0,0.02), L~U(0.2,2.0) m, mass~U(0.1,5) kg (irrelevant), n=400, seed 20261228. Dev 300 / final 100.

## Configuration

`config.json`.

## Execution graph

`execution_graph.json` (includes failed random_forest probe).

## Results

```
features,cv_rmse,cv_r2
mean_only,0.53916,-0.00604
raw_L_mass,0.06937,0.98335
raw_L_only,0.06926,0.98340
physics_sqrtL,0.03566,0.99560
physics_sqrtL_mass,0.03570,0.99559
```
Coefficients physics+mass: intercept 0.0008, sqrtL 2.0049 (theory 2.0061), mass 0.00000 (theory 0).
Sealed final MSE physics 0.000445 vs raw baseline 0.005599; seal intact True, holdout_clean True.
Calibration: {'n': 100, 'brier_score': 0.014002821288416671, 'log_loss': 0.05372872974836224, 'ece': 0.04373784159414503, 'mce': 0.5476962960399999, 'reliability_bins': [{'bin': [0.0, 0.2], 'count': 44, 'mean_predicted': 0.012587845402948201, 'observed_rate': 0.0}, {'bin': [0.2, 0.4], 'count': 6, 'mean_predicted': 0.3210257932959195, 'observed_rate': 0.0}, {'bin': [0.4, 0.6], 'count': 2, 'mean_predicted': 0.4523037039600001, 'observed_rate': 1.0}, {'bin': [0.6, 0.8], 'count': 1, 'mean_predicted': 0.7402539629708338, 'observed_rate': 1.0}, {'bin': [0.8, 1.0], 'count': 47, 'mean_predicted': 0.9885398814297851, 'observed_rate': 1.0}], 'auc': 1.0, 'calibration_intercept': 14.081412335344314, 'calibration_slope': 33.85410889748322, 'prevalence': 0.5, 'assumptions': ['ECE depends on binning; bins reported', 'ideal calibration: intercept 0, slope 1', 'AUC measures ranking, not calibration']}.

## Uncertainty

CV fold variation in results.json; paired bootstrap in sealed final; noise floor known only because synthetic.

## Negative results

- tool_invocation_failure: model must be mean|linear|ridge Deliberate probe of a known limitation; kept as a negative result.
- calibration_under_separation: Threshold classifier AUC=1.0 but calibration slope 33.9 / intercept 14.1 (ECE 0.044). Perfect ranking with near-separation makes logistic calibration coefficients explode; AUC is not calibration. Kept as the calibration cautionary result.

## Limitations

- Sia CV instrument: mean|linear|ridge only; no tree/kernel/NN models — scientific-ML conclusions are bounded by that.
- Synthetic noise is homoscedastic Gaussian; real timing error is not.
- Sealing detects tampering; it cannot stop reading data the agent already holds (tool's own documented limit).

## Evidence records

`evidence.json`; audit healthy=True.

## Verdict

Domain knowledge as a feature beats generic raw features by a wide margin and the irrelevant variable is correctly ignored; bounded by Sia's linear-only ML instrument.

## Reproducibility package

This directory is the package: `config.json` (config + seeds), `environment.json` (environment/dependency manifest; generated pre-release, so its commit field predates the release — this package corresponds to the Sia Research Lab v0.3.0 release, github.com/YuhanLabsAI/Sia/releases/tag/v0.3.0, which is the revision to cite), data files with SHA-256 in `results.json`, `results.json` (raw + processed results, negative results), `evidence.json`, `execution_graph.json`, `figures/`, `tables/`, `run.log`, and `reproducibility/` (package.json, manifest.sha256, ro-crate-metadata.json, prov.json).

Rerun:

```bash
cd <repo-root> && PYTHONPATH=src python3 studies/phase3/06_scientific_ml/run_study.py
```
