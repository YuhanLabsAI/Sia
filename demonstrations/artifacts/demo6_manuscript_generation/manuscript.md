# Validating an Agent-Operated Scientific Toolkit Against Known References

Sia Research Lab demonstration (host-agent authored)

## Abstract

We report measured validation of Phase II Sia tools against hand-computed, analytical and known-effect references. All numbers are taken from the measured benchmark artifact; no result is asserted without an evidence link.

**Keywords:** validation, benchmarks, meta-analysis, sensitivity analysis

## Introduction

Agent-operated toolkits must prove their instruments against known answers before their outputs can be trusted. Random-effects pooling follows [@dersimonian1986]; Sobol indices follow the variance-decomposition framework of [@saltelli2010] applied to the Ishigami function [@ishigami1990].

## Methods

Each benchmark task states its reference and tolerance before measurement, uses fixed seeds, and records failures as failures. Synthetic fixtures are labeled synthetic.

## Results

Phase II benchmark suite: 10/10 tasks passed their pre-stated tolerances. Meta-analysis fixed-effect estimate matched the hand-computed reference with abs error 0. Power at d=0.5, n=64/group measured 0.80146 vs reference 0.8015. Sobol worst-index abs error on Ishigami was 0.0451033 at base_samples=4096.

**Table: Phase II benchmark results (measured)**

| task | value | reference | abs error | verdict |
| --- | --- | --- | --- | --- |
| phase2-ablation-factorial-interaction | 4 | 4 | 0 | pass |
| phase2-causal-aipw-known-effect | 2.05313 | 2 | 0.0531306 | pass |
| phase2-causal-did-known-effect | 2.55063 | 2.5 | 0.0506319 | pass |
| phase2-causal-iv-known-effect | 2.95172 | 3 | 0.0482831 | pass |
| phase2-meta-analysis-reference | 0.304082 | 0.304082 | 0 | pass |
| phase2-power-analysis-reference | 0.80146 | 0.8015 | 4.04421e-05 | pass |
| phase2-publishing-export-correctness | 7 | 7 | 0 | pass |
| phase2-sealed-tamper-detection | 2 | 2 | 0 | pass |
| phase2-sobol-ishigami | 0.0451033 | 0 | 0.0451033 | pass |
| phase2-timeseries-forecast-vs-naive | 0.242039 | 1 | 0.757961 | pass |

## Limitations

Validation covers the tested fixtures and tolerances only; it does not establish correctness on arbitrary real-world data, nor any host-agent behavioral improvement (see HOST_AGENT_EVALUATION_REPORT.md).

## References

- [@dersimonian1986] DerSimonian, R., Laird, N. (1986) Meta-analysis in clinical trials. Controlled Clinical Trials.
- [@saltelli2010] Saltelli, A., Annoni, P., Azzini, I., Campolongo, F., Ratto, M., Tarantola, S. (2010) Variance based sensitivity analysis of model output. Design and estimator for the total sensitivity index. Computer Physics Communications.
- [@ishigami1990] Ishigami, T., Homma, T. (1990) An importance quantification technique in uncertainty analysis for computer models. Proceedings of ISUMA '90.
