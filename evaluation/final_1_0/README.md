# Sia 1.0 final evaluation (public tree)

Preregistration, public benchmark v2 tasks/data, scoring code, pilot
results (both attempts), provenance/sealed/case-study/ablation reruns,
and utility metrics. See `FINAL_EVALUATION_REPORT.md`.

Hidden answers are intentionally excluded from the public tree:
`benchmark_v2/hidden/`, `benchmark_v2/generate_tasks.py` (planted
truths), and `pilot/hidden_refs.json` are withheld by the evaluator so
future evaluated agents cannot read the references from the repository.
The retained `benchmark_v2/MANIFEST.sha256` records the pre-run seal;
withheld entries are unverifiable from the public tree by design.
