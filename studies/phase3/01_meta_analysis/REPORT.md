# Meta-analysis of BCG vaccine efficacy (Colditz et al. 1994, 13 trials): pooling, heterogeneity, latitude meta-regression

- Study id: `phase3-01-meta-analysis`
- Domain: evidence synthesis / meta-analysis
- Date: 2026-12-28 (Phase III)
- Data provenance: REAL published data: Colditz et al. (1994) JAMA 271:698-702 trial counts via the metafor replication table (accessed 2026-12-28), reused from evaluation/trackb/bcg_data.csv in this repo.
- Philosophy: host agent = scientist, Sia = laboratory; tools chosen freely by the agent, no mandatory pipeline; no internal LLM; zero paid services.

## Question

Does BCG vaccination reduce TB incidence across the 13 published trials, how heterogeneous is the effect, and does absolute latitude explain the heterogeneity?

## Hypotheses

H1: pooled log OR < 0 (BCG protective on average). H2: heterogeneity is large (I2 > 75%). H3: effect strengthens (more negative log OR) with absolute latitude.

## Methodology (agent's tool choices)

Agent chose: recompute log-OR/variance from 2x2 counts (transcription check vs the file's yi column, max diff 0.00e+00); `sia.meta.pool` (FE + DL random effects + Hartung-Knapp CI + prediction interval); `sia.meta.meta_regression` on latitude; `sia.meta.subgroup` by allocation; `sia.meta.leave_one_out`; forest/funnel figures; `sia.evidence.graph_audit` on the claim graph. REML was considered and rejected as unavailable in Sia (labelled limitation, not simulated).

## Data sources

REAL published data: Colditz et al. (1994) JAMA 271:698-702 trial counts via the metafor replication table (accessed 2026-12-28), reused from evaluation/trackb/bcg_data.csv in this repo. Effect sizes recomputed from counts in run_study.py.

## Configuration

`config.json` (alpha=0.05, log OR, DL + HK). No randomness; no seeds needed.

## Execution graph

`execution_graph.json` — every invocation above, in order, with parameter/result hashes.

## Results

- Fixed-effect log OR -0.4361 (OR 0.647), CI [-0.519, -0.353].
- Random-effects (DL) log OR -0.7474 (OR 0.474), 95% CI [-1.124, -0.371]; Hartung-Knapp CI [-1.155, -0.339].
- Heterogeneity: Q=163.2 (df=12, p=1.2e-28), I2=92.6%, tau2_DL=0.3663.
- Prediction interval [-2.088, 0.598] — crosses 0 (negative result, kept).
- Latitude meta-regression: slope -0.0315 log-OR/degree (SE 0.0063, p=5e-07), R2 analog 85.1%, residual tau2 0.0504 vs null 0.3378.
- Subgroup (allocation) and leave-one-out: full numbers in `results.json`.

## Uncertainty

CIs, Hartung-Knapp interval and prediction interval above; tau2 is DL (biased at small k); latitude slope is ecological.

## Negative results

- prediction_interval_crosses_null: 95% prediction interval [-2.088, 0.598] includes no effect despite a significant pooled mean. The average effect is protective, but a new similar trial could plausibly find no benefit; the mean alone overstates generalisability. Kept, not hidden.

## Limitations

- DerSimonian-Laird tau^2 only; REML pooling is not implemented in Sia (documented gap), so tau^2 may be biased with k=13.
- Latitude is an ecological (trial-level) moderator; association is not proof of a biological latitude mechanism.
- Allocation method subgroups are small (k=4-7); subgroup contrasts are exploratory.

## Evidence records

`evidence.json` (3 claims); structural audit healthy=True.

## Verdict

H1, H2, H3 supported on these data; the prediction interval warns against claiming benefit in every new setting.

## Reproducibility package

This directory is the package: `config.json` (config + seeds), `environment.json` (environment/dependency manifest; generated pre-release, so its commit field predates the release — this package corresponds to the Sia Research Lab v0.3.0 release, github.com/YuhanLabsAI/Sia/releases/tag/v0.3.0, which is the revision to cite), data files with SHA-256 in `results.json`, `results.json` (raw + processed results, negative results), `evidence.json`, `execution_graph.json`, `figures/`, `tables/`, `run.log`, and `reproducibility/` (package.json, manifest.sha256, ro-crate-metadata.json, prov.json).

Rerun:

```bash
cd <repo-root> && PYTHONPATH=src python3 studies/phase3/01_meta_analysis/run_study.py
```
