# Time-series forecasting bake-off on a seasonal synthetic series, with structural-break negative-result arm

- Study id: `phase3-03-time-series-forecasting`
- Domain: time-series forecasting
- Date: 2026-12-28 (Phase III)
- Data provenance: SYNTHETIC, generated in run_study.py (seed 20261228): trend+annual seasonality+Gaussian noise, n=120 months; break arm adds +8 level shift at t=84. No real series is bundled in this repo and none was invented from memory.
- Philosophy: host agent = scientist, Sia = laboratory; tools chosen freely by the agent, no mandatory pipeline; no internal LLM; zero paid services.

## Question

Which Sia forecaster wins rolling-origin evaluation on trend+seasonality+noise, do intervals cover, and how badly do all methods fail across a structural break?

## Hypotheses

H1: drift/Holt beat naive/SES on trending data. H2: all methods are hurt by unmodelled seasonality (RMSE >> noise sd 0.8). H3: forecast across a level break fails catastrophically.

## Methodology (agent's tool choices)

ADF, decomposition, ACF for diagnosis; rolling-origin CV (origins at 72/84/96, horizon 12) for selection; 12-step holdout never used in selection; leakage probe; change-point + break arm; deliberate holt_winters probe to document the missing seasonal method.

## Data sources

SYNTHETIC, generated in run_study.py (seed 20261228): trend+annual seasonality+Gaussian noise, n=120 months; break arm adds +8 level shift at t=84. No real series is bundled in this repo and none was invented from memory.

## Configuration

`config.json` (seed, methods, horizon).

## Execution graph

`execution_graph.json` (includes the failed holt_winters probe node).

## Results

```
method,cv_rmse,cv_mae,holdout_rmse,holdout_bias,coverage
naive,2.9084,2.4636,2.8225,2.1224,12/12
drift,2.2041,1.8944,2.4193,0.4702,12/12
ses,2.9315,2.4883,2.8390,2.1442,12/12
holt,9.8712,7.1897,15.0376,-12.1610,12/12
ar,3.6503,3.2627,2.4763,1.8745,12/12
```
ADF: cannot reject unit root (consistent with non-stationarity; also low power against near-unit-root alternatives) (statistic 0.334).
Change points on break arm: {'change_points': [13, 18, 24, 31, 37, 42, 49, 54, 60, 67, 72, 84, 97, 102, 109, 115], 'segments': [{'start': 0, 'end': 13, 'mean': 21.765795792647836, 'n': 13}, {'start': 13, 'end': 18, 'mean': 26.614631327832377, 'n': 5}, {'start': 18, 'end': 24, 'mean': 23.192036286362953, 'n': 6}, {'start': 24, 'end': 31, 'mean': 28.56658540946574, 'n': 7}, {'start': 31, 'end': 37, 'mean': 26.53059990672865, 'n': 6}, {'start': 37, 'end': 42, 'mean': 32.185801262491026, 'n': 5}, {'start': 42, 'end': 49, 'mean': 29.582190825223822, 'n': 7}, {'start': 49, 'end': 54, 'mean': 35.23007611283835, 'n': 5}, {'start': 54, 'end': 60, 'mean': 32.37582882714108, 'n': 6}, {'start': 60, 'end': 67, 'mean': 37.32281822564083, 'n': 7}, {'start': 67, 'end': 72, 'mean': 34.892286024944475, 'n': 5}, {'start': 72, 'end': 84, 'mean': 39.77319638763876, 'n': 12}, {'start': 84, 'end': 97, 'mean': 50.487795099808295, 'n': 13}, {'start': 97, 'end': 102, 'mean': 55.15108439601918, 'n': 5}, {'start': 102, 'end': 109, 'mean': 52.5636992376857, 'n': 7}, {'start': 109, 'end': 115, 'mean': 58.05680760713028, 'n': 6}, {'start': 115, 'end': 120, 'mean': 54.965908913272116, 'n': 5}], 'n': 120, 'sigma_estimate': 1.0638227173569519, 'penalty': 10.836188571015123, 'method': 'binary segmentation on mean shifts, BIC-type penalty (2 log n * sigma^2), sigma from MAD of differences', 'assumptions': ['piecewise-constant mean, constant variance; variance changes are not detected', 'penalty_factor trades false positives vs missed shifts; inspect segment means, not just count', 'autocorrelated noise inflates false detections']}.
Break-arm Holt RMSE: 6.96294546415828.

## Uncertainty

Prediction-interval coverage per method in the table (12 points only — coverage estimate is itself noisy).

## Negative results

- tool_invocation_failure: method must be naive|mean|drift|ses|holt|ar Deliberate probe of a known limitation; kept as a negative result.
- structural_break_forecast_failure: Holt forecast across planted +8 level shift: RMSE 6.96 (vs seasonal noise sd 0.8). No univariate forecaster can foresee an unannounced level shift; kept as the honest failure arm. Change-point detection after the fact is the mitigation, not foresight.
- change_point_over_segmentation: Change-point tool reported 16 points [13, 18, 24, 31, 37, 42, 49, 54, 60, 67, 72, 84, 97, 102, 109, 115] on a trending seasonal series; only t=84 is the planted break. Piecewise-constant-mean detection on trend+seasonality over-segments (its own assumptions state this). The planted break is among the detections, but precision is poor; detrending/deseasonalising first is required.

## Limitations

- No seasonal forecaster in Sia (no Holt-Winters/SARIMA); on seasonal data every available method is misspecified — this study quantifies that gap instead of hiding it.
- Single synthetic DGP; rankings do not transfer automatically to real series.
- ADF stationarity test has low power; conclusion is 'cannot reject', never 'proven non-stationary'.

## Evidence records

`evidence.json`; audit healthy=True.

## Verdict

CV winner drift, holdout winner drift. Seasonality gap and break failure are the real findings: Sia needs a seasonal forecaster before monthly-data claims.

## Reproducibility package

This directory is the package: `config.json` (config + seeds), `environment.json` (environment/dependency manifest; generated pre-release, so its commit field predates the release — this package corresponds to the Sia Research Lab v0.3.0 release, github.com/YuhanLabsAI/Sia/releases/tag/v0.3.0, which is the revision to cite), data files with SHA-256 in `results.json`, `results.json` (raw + processed results, negative results), `evidence.json`, `execution_graph.json`, `figures/`, `tables/`, `run.log`, and `reproducibility/` (package.json, manifest.sha256, ro-crate-metadata.json, prov.json).

Rerun:

```bash
cd <repo-root> && PYTHONPATH=src python3 studies/phase3/03_time_series_forecasting/run_study.py
```
