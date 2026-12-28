# Cross-Domain Studies Report (Phase III)

> Root copy (Phase III consolidation, 2026-12-28): adapted from `studies/phase3/CROSS_DOMAIN_STUDIES_REPORT.md` with relative links rewritten for the repository root. The original at `studies/phase3/CROSS_DOMAIN_STUDIES_REPORT.md` is kept unchanged and remains the study-local version.

Eight end-to-end studies executed 2026-12-28 by the host agent (scientist) using Sia instruments (laboratory). Tools were chosen freely per study — no mandatory pipeline. No internal LLM; zero paid services. Real published data where available (Study 01; Study 08 frozen real search corpus, pilot-bounded); synthetic data elsewhere is clearly labelled with known ground truth. Negative results are kept in every package. This summary is generated from executed `results.json` files by `studies/phase3/run_all.py`.

| # | study | data | tools executed | failed probes | headline |
|---|---|---|---|---|---|
| 01 | [Meta-analysis of BCG vaccine efficacy (Colditz et al. 1994, 13 trials): pooling, heterogeneity, latitude meta-regression](studies/phase3/01_meta_analysis/REPORT.md) | REAL published data | 7 | 0 | I2_pct=92.64547774458556; ci95=[-1.1242206092806333, -0.3705640901836412]; hartung_knapp_ci95=[-1.155344417179382, -0.33944028228489265]; latitude_slope_p=5.04307240167725e-07 |
| 02 | [Causal inference under measured confounding: naive vs propensity vs AIPW vs IV vs DiD against known truth](studies/phase3/02_causal_inference/REPORT.md) | SYNTHETIC, generated in run_study.py with fixed seeds and known ground truth (ATE=1.76 main arm; IV effect 1.5; DiD ATT 2.5). No real persons. | 10 | 0 | AIPW +mediator (wrong)=1.4373903405301571; AIPW ATE=1.8090240092147367; IPW ATE=1.8826301898666344; matching ATT=1.8259586095014337 |
| 03 | [Time-series forecasting bake-off on a seasonal synthetic series, with structural-break negative-result arm](studies/phase3/03_time_series_forecasting/REPORT.md) | SYNTHETIC, generated in run_study.py (seed 20261228) | 18 | 1 | best_cv=drift; best_holdout=drift |
| 04 | [Symbolic discovery of known laws: quadratic, Kepler power law, and an out-of-grammar negative arm](studies/phase3/04_symbolic_discovery/REPORT.md) | SYNTHETIC samples from stated ground-truth laws, generated in run_study.py with fixed seeds. Kepler arm mimics T^2 proportional to a^3 (y=x^1.5) with 1% multiplicative noise. | 6 | 0 | kepler_noisy={'expression': '(x * sqrtabs(x))', 'mse': 0.002646302952586063, 'r_squared': 0.9996276001791451}; quadratic_noiseless={'expression': '((x + (x * ((x + 2.0) + x))) + 1. |
| 05 | [Algorithm optimization: Rosenbrock/Ackley bake-off and measured sorting scaling exponents](studies/phase3/05_algorithm_optimization/REPORT.md) | Benchmark functions with known optima (Rosenbrock, Ackley — standard test functions, formulas stated in config) and timings measured in run_study.py on this machine (seeded inputs). No external data. | 12 | 0 |  |
| 06 | [Scientific ML: physics-informed features for pendulum period, with sealed final evaluation](studies/phase3/06_scientific_ml/REPORT.md) | SYNTHETIC from T=2*pi*sqrt(L/9.81) + N(0,0.02), L~U(0.2,2.0) m, mass~U(0.1,5) kg (irrelevant), n=400, seed 20261228. Dev 300 / final 100. | 12 | 1 |  |
| 07 | [Global sensitivity analysis of the Ishigami function: Sobol recovery, convergence, and the OAT interaction trap](studies/phase3/07_global_sensitivity/REPORT.md) | Model-defined | 7 | 0 | max_err_N4096=0.021568628555413583; x3_S1=0.0010128307771047175; x3_ST=0.24504324755535542 |
| 08 | [Pilot systematic literature review: tau2 estimators, Hartung-Knapp and prediction intervals](studies/phase3/08_systematic_literature_review/REPORT.md) | REAL search records frozen 2026-12-28 from three stated web-search queries (titles/URLs verbatim in data/search_corpus.json). Pilot only — see BLOCKED items. | 4 | 0 |  |

## Blocked / bounded items (labelled, not hidden)

- Study 08 is a **pilot** systematic review: definitive SLR is BLOCKED on bibliographic-database access, full texts and dual screening.
- REML meta-analysis pooling, seasonal (Holt-Winters/SARIMA) forecasting, and non-linear ML models are not implemented in Sia; studies 01/03/06 quantify around those gaps and record failed probes.
- Commit SHA is a placeholder in every package: this checkout has no local .git directory.
- Agent-level skill/prompt ablation: **Not Yet Tested** (behavioural track; see ABLATION_STUDY_REPORT.md).

## Companion reports

- `ABLATION_STUDY_REPORT.md` — tool-level ablations executed; agent-level placeholders.
- `REPRODUCIBILITY_GUIDE.md` — package format, exporters, validation, rerun commands.
- `studies/phase3/skills_evaluation/EVALUATION.md` — 37 skills / 29 prompts / 16 domain packs structural audit.

## 01_meta_analysis — evidence synthesis / meta-analysis

- Question: Does BCG vaccination reduce TB incidence across the 13 published trials, how heterogeneous is the effect, and does absolute latitude explain the heterogeneity?
- Data: REAL published data: Colditz et al. (1994) JAMA 271:698-702 trial counts via the metafor replication table (accessed 2026-12-28), reused from evaluation/trackb/bcg_data.csv in this repo.
- Headline: `{"I2_pct": 92.64547774458556, "ci95": [-1.1242206092806333, -0.3705640901836412], "hartung_knapp_ci95": [-1.155344417179382, -0.33944028228489265], "latitude_slope_p": 5.04307240167725e-07, "latitude_slope_per_degree": -0.03153380350813455, "log_or_random_effects": -0.7473923497321373, "meta_regression_R2_analog_pct": 85.06890257583233, "or_random_effects": 0.47359992691415015, "prediction_interval": [-2.088280904858685, 0.5979253638865913], "tau2_dl": 0.3663434067255993}`
- Negative results: 1 recorded (see 01_meta_analysis/REPORT.md)
- Limitations: DerSimonian-Laird tau^2 only; REML pooling is not implemented in Sia (documented gap), so tau^2 may be biased with k=13.; Latitude is an ecological (trial-level) moderator; association is not proof of a biological latitude mechanism.; Allocation method subgroups are small (k=4-7); subgroup contrasts are exploratory.
- Package: `studies/phase3/01_meta_analysis/` (REPORT.md, config.json, results.json, evidence.json, execution_graph.json, figures/, tables/, reproducibility/)
- Rerun: `PYTHONPATH=src python3 studies/phase3/01_meta_analysis/run_study.py`

## 02_causal_inference — causal inference

- Question: Which estimators recover a known ATE under measured confounding, how large is naive bias, what does mediator adjustment do, and how fragile is the estimate to unmeasured confounding (E-value)?
- Data: SYNTHETIC, generated in run_study.py with fixed seeds and known ground truth (ATE=1.76 main arm; IV effect 1.5; DiD ATT 2.5). No real persons.
- Headline: `{"AIPW +mediator (wrong)": 1.4373903405301571, "AIPW ATE": 1.8090240092147367, "IPW ATE": 1.8826301898666344, "matching ATT": 1.8259586095014337, "naive": 3.23608751707854}`
- Negative results: 2 recorded (see 02_causal_inference/REPORT.md)
- Limitations: Synthetic DGP is favourable to the fitted models (logistic PS, linear outcome are correctly specified); real data will not be.; Unconfoundedness is untestable; E-value bounds, not eliminates, that risk.; Matching SE ignores PS estimation (tool states this itself).
- Package: `studies/phase3/02_causal_inference/` (REPORT.md, config.json, results.json, evidence.json, execution_graph.json, figures/, tables/, reproducibility/)
- Rerun: `PYTHONPATH=src python3 studies/phase3/02_causal_inference/run_study.py`

## 03_time_series_forecasting — time-series forecasting

- Question: Which Sia forecaster wins rolling-origin evaluation on trend+seasonality+noise, do intervals cover, and how badly do all methods fail across a structural break?
- Data: SYNTHETIC, generated in run_study.py (seed 20261228): trend+annual seasonality+Gaussian noise, n=120 months; break arm adds +8 level shift at t=84. No real series is bundled in this repo and none was invented from memory.
- Headline: `{"best_cv": "drift", "best_holdout": "drift"}`
- Negative results: 3 recorded (see 03_time_series_forecasting/REPORT.md)
- Limitations: No seasonal forecaster in Sia (no Holt-Winters/SARIMA); on seasonal data every available method is misspecified — this study quantifies that gap instead of hiding it.; Single synthetic DGP; rankings do not transfer automatically to real series.; ADF stationarity test has low power; conclusion is 'cannot reject', never 'proven non-stationary'.
- Package: `studies/phase3/03_time_series_forecasting/` (REPORT.md, config.json, results.json, evidence.json, execution_graph.json, figures/, tables/, reproducibility/)
- Rerun: `PYTHONPATH=src python3 studies/phase3/03_time_series_forecasting/run_study.py`

## 04_symbolic_discovery — mathematical / symbolic discovery

- Question: Does symbolic regression recover known laws from samples (exact, noisy, out-of-grammar), and does exact symbolic verification confirm the recovered form?
- Data: SYNTHETIC samples from stated ground-truth laws, generated in run_study.py with fixed seeds. Kepler arm mimics T^2 proportional to a^3 (y=x^1.5) with 1% multiplicative noise.
- Headline: `{"kepler_noisy": {"expression": "(x * sqrtabs(x))", "mse": 0.002646302952586063, "r_squared": 0.9996276001791451}, "quadratic_noiseless": {"expression": "((x + (x * ((x + 2.0) + x))) + 1.0)", "mse": 3.1205701967203134e-31, "r_squared": 1.0}, "sin_out_of_grammar": {"expression": "(((x / (sqrtabs(x) - sin(3.0))) / sqrtabs((x / x))) / cos(0.5))", "mse": 0.05796667217879175, "r_squared": 0.9750244702277575}}`
- Negative results: 2 recorded (see 04_symbolic_discovery/REPORT.md)
- Limitations: Genetic-programming search is stochastic; a different seed may find a different (possibly worse) expression.; Fit is not proof and not novelty: an expression that fits samples can still be wrong between/ beyond them.; Grammar limits (operators/constants) bound what can be discovered; the sin arm demonstrates this.
- Package: `studies/phase3/04_symbolic_discovery/` (REPORT.md, config.json, results.json, evidence.json, execution_graph.json, figures/, tables/, reproducibility/)
- Rerun: `PYTHONPATH=src python3 studies/phase3/04_symbolic_discovery/run_study.py`

## 05_algorithm_optimization — algorithm optimization

- Question: Which optimizer wins on Rosenbrock vs Ackley at stated budgets, where does each fail, and what scaling exponents do measured sort timings imply?
- Data: Benchmark functions with known optima (Rosenbrock, Ackley — standard test functions, formulas stated in config) and timings measured in run_study.py on this machine (seeded inputs). No external data.
- Headline: `{}`
- Negative results: 3 recorded (see 05_algorithm_optimization/REPORT.md)
- Limitations: Single seed per stochastic optimizer; rankings are indicative, not a benchmark suite result.; Timings are machine/load dependent; only exponents within tolerance are claimed reproducible.; Grid search in 2-D does not scale; shown deliberately.
- Package: `studies/phase3/05_algorithm_optimization/` (REPORT.md, config.json, results.json, evidence.json, execution_graph.json, figures/, tables/, reproducibility/)
- Rerun: `PYTHONPATH=src python3 studies/phase3/05_algorithm_optimization/run_study.py`

## 06_scientific_ml — scientific machine learning

- Question: Does sqrt(L) physics feature beat raw features for pendulum period prediction, is irrelevant mass ignored, and does the winner hold sealed?
- Data: SYNTHETIC from T=2*pi*sqrt(L/9.81) + N(0,0.02), L~U(0.2,2.0) m, mass~U(0.1,5) kg (irrelevant), n=400, seed 20261228. Dev 300 / final 100.
- Headline: `{}`
- Negative results: 2 recorded (see 06_scientific_ml/REPORT.md)
- Limitations: Sia CV instrument: mean|linear|ridge only; no tree/kernel/NN models — scientific-ML conclusions are bounded by that.; Synthetic noise is homoscedastic Gaussian; real timing error is not.; Sealing detects tampering; it cannot stop reading data the agent already holds (tool's own documented limit).
- Package: `studies/phase3/06_scientific_ml/` (REPORT.md, config.json, results.json, evidence.json, execution_graph.json, figures/, tables/, reproducibility/)
- Rerun: `PYTHONPATH=src python3 studies/phase3/06_scientific_ml/run_study.py`

## 07_global_sensitivity — global sensitivity analysis

- Question: Does Sia's Sobol implementation recover analytic Ishigami indices, at what sample size, and does OAT miss the x3 interaction?
- Data: Model-defined: Ishigami function (Ishigami & Homma 1990) with analytic indices from the sensitivity-analysis literature (Saltelli et al.); samples generated by the Sia Sobol tool with fixed seeds. No external dataset.
- Headline: `{"max_err_N4096": 0.021568628555413583, "x3_S1": 0.0010128307771047175, "x3_ST": 0.24504324755535542}`
- Negative results: 1 recorded (see 07_global_sensitivity/REPORT.md)
- Limitations: One test function; recovery here does not certify Sobol estimates on discontinuous/high-dimensional models.; Bootstrap CIs from the tool assume the Saltelli sampling design; correlated inputs would invalidate standard Sobol interpretation.; OAT comparison is at one base point; OAT conclusions are base-point dependent by construction.
- Package: `studies/phase3/07_global_sensitivity/` (REPORT.md, config.json, results.json, evidence.json, execution_graph.json, figures/, tables/, reproducibility/)
- Rerun: `PYTHONPATH=src python3 studies/phase3/07_global_sensitivity/run_study.py`

## 08_systematic_literature_review — systematic literature review

- Question: What do methodological studies conclude about DL vs REML tau2, Hartung-Knapp intervals, and prediction intervals in random-effects meta-analysis?
- Data: REAL search records frozen 2026-12-28 from three stated web-search queries (titles/URLs verbatim in data/search_corpus.json). Pilot only — see BLOCKED items.
- Headline: `{}`
- Negative results: 1 recorded (see 08_systematic_literature_review/REPORT.md)
- Limitations: BLOCKED (definitive SLR): general web search is not a bibliographic database (no PubMed/Scopus/Web of Science coverage, no controlled vocabulary, ranking opaque).; BLOCKED (full-text stage): no full texts retrieved; screening/synthesis rest on titles + search snippets only.; Single agent screener; no dual independent screening or inter-rater agreement; no risk-of-bias assessment possible from snippets.; Future-dated/SEO content appeared in results; eligibility rules excluded non-peer-reviewed sources, which is itself reported as a finding about the search route.
- Package: `studies/phase3/08_systematic_literature_review/` (REPORT.md, config.json, results.json, evidence.json, execution_graph.json, figures/, tables/, reproducibility/)
- Rerun: `PYTHONPATH=src python3 studies/phase3/08_systematic_literature_review/run_study.py`

