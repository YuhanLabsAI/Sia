---
name: time-series-analysis
description: Analyse and forecast ordered data without leakage: stationarity, decomposition, autocorrelation, change points, time-aware cross-validation and forecast intervals.
---

# Time-Series Analysis

Analyse and forecast ordered data without leakage: stationarity, decomposition, autocorrelation, change points, time-aware cross-validation and forecast intervals.

You are the scientist. This skill is an optional, adaptable method — modify, combine,
or ignore steps when your judgment and evidence say so. Sia supplies instruments;
it does not set your objectives or conclusions.

## When to use

observations are time-ordered and dependence, trend/seasonality or forecast honesty matters.

## When not to use

rows are exchangeable — use ordinary cross-validation; or the series is too short/irregular for the claimed method.

## Assumptions

Timestamps are accurate and spacing is known; the future resembles the past only where regime stability is argued, not assumed.

## Method (adapt freely)

1. Plot and decompose: trend, seasonality, level shifts.
2. Check stationarity and autocorrelation; difference/transform with reasons.
3. Leakage-check every feature's timestamp against the target.
4. Validate with time-aware CV against naive/drift baselines.
5. Forecast with intervals; monitor coverage as new data arrives.

## Instruments (Sia tools)

- `sia.timeseries.stationarity`
- `sia.timeseries.decompose`
- `sia.timeseries.autocorrelation`
- `sia.timeseries.change_points`
- `sia.timeseries.forecast`
- `sia.timeseries.cross_validation`
- `sia.timeseries.leakage_check`

## Tool discovery

Discover exact schemas at runtime before invoking: SRP operations
`sia.capabilities.list`, `sia.tools.list` and `sia.tools.describe` (in the Python
SDK: `lab.capabilities()`, `lab.registry.describe_tool(tool_id)`). Availability
depends on installed engines/optional adapters; network tools additionally need
explicit user authorization (`network_allowed=True`). If a listed tool is absent
in your install, record the substitution in provenance instead of simulating it.

## Input construction

Supply the series in time order with horizon/method for forecasting; run leakage check with feature timestamps vs target timestamp before modelling; deseasonalise before non-seasonal forecast methods.

## Worked example

```python
from sia import SiaLab

lab = SiaLab()
series = [10.2, 11.1, 11.8, 13.0, 13.9, 15.2, 15.8, 17.1, 18.0, 19.2]
print(lab.invoke("sia.timeseries.forecast", {"series": series, "horizon": 3, "method": "drift"}))
print(lab.invoke("sia.timeseries.leakage_check", {"features": [{"name": "lag1", "timestamp": 3}], "target_timestamp": 4}))
```

## Result interpretation

Forecast intervals from these tools are Gaussian with parameter uncertainty ignored — treat as lower bounds on uncertainty. In-sample fit is not forecast skill; time-series CV error is the honest estimate.

## Verification

- [ ] Leakage check clean and pipeline preprocessing fit on past only.
- [ ] Out-of-sample comparison vs naive baseline reported.
- [ ] Interval coverage checked on held-out tail.
- [ ] Forecast beats naive/drift baselines out-of-sample or that failure is reported; no feature timestamp reaches the target time.

## Failure modes and failure handling

- Random K-fold CV on time-ordered data leaking the future.
- Features computed from windows that include the target period.
- Reporting point forecasts without intervals or baselines.

Recovery: On regime change (change point), shorten the training window or model the break explicitly; never shuffle time-ordered rows to make CV look better.

## Limitations

No seasonal forecasting methods; stationarity/change-point tests have low power on short series and multiple-testing issues on long ones.

## Evidence requirements

Stationarity/decomposition diagnostics, leakage check result, time-aware CV errors vs naive/drift baselines, interval coverage on held-out tail.

## References

Methodological grounding is summarized in `scientific-methods/` where applicable.
Verify every citation against its primary source before relying on it; never
invent references, DOIs, measurements, or benchmark results.
