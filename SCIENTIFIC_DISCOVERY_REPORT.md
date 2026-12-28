# Scientific Discovery Evaluation — Phase III

Code: `evaluation/phase3/discovery/run_discovery.py` ·
Raw results: `evaluation/phase3/discovery/results.json` ·
Run: `python3 evaluation/phase3/discovery/run_discovery.py` (deterministic,
zero cost, no internal LLM; Sia tools + declared host computation).

## Design

Each task generator holds hidden ground truth; solver code receives only
observations. Scoring compares solver output against the withheld truth,
on held-out data where applicable. Negative and inconclusive results are
kept in the results file, not dropped.

## Honest taxonomy (claims ceiling)

| Label | Meaning |
|---|---|
| Reproduction | Same data+code+config rerun gives the same result |
| Replication | Independent data/method reaches the same conclusion |
| Known-answer solving | Answer already known (benchmark/textbook); measures the solver, not novelty |
| Unseen solving | Truth withheld from the solver but known to the task generator (synthetic); measures recovery |
| Candidate discovery | A candidate relationship/claim, not yet independently verified |
| Verified novel discovery | New to science and independently verified — **none claimed here (0)** |

Every ground truth in this evaluation is synthetic or known mathematics,
so no result can exceed "unseen solving" / "candidate discovery" by
construction. Claiming more would be fabrication.

## Measured results (10 tasks: 9 pass, 1 partial, 0 fail/error)

| ID | Category | Taxonomy | Measured outcome |
|---|---|---|---|
| D1 | Conjecture testing | Known-answer + inconclusive | Counterexample to n²+n+41 prime found at n=40 (1681=41², exact). Goldbach search below 2000 found no counterexample — **inconclusive, explicitly not a proof** |
| D2 | Symbolic discovery | Candidate discovery | Sia symbolic regression (pop 100, gen 50): train R²=0.9854, **held-out R²=0.9858** vs true 2x²−3x+1 — good approximation, **exact form not recovered → partial**. Host OLS with the model class given recovers coefficients to 8.9e-16 (known-answer, not discovery) |
| D3 | Algorithm optimization | Known-answer | Nelder–Mead Rosenbrock value 2.86e-10 at (1.000006, 1.000014); evolutionary Ackley value 0.00327 near (0,0). Global optimality not claimed |
| D4 | Hidden relationship | Unseen solving | BIC subset selection recovered exactly {x1·x2, x3}, coefficients 3.007 / −2.011 (truth 3 / −2), held-out R²=0.9917; irrelevant x4/x5 excluded. Conditional on true terms being in the declared library — stated |
| D5 | Hypothesis evaluation | Unseen solving | True effect 0.8: p=2.35e-08 → reject H0 ✓. True null: p=0.462 → fail to reject ✓. One seeded trial each; this is **not** a Type-I/power rate |
| D6 | Model selection | Unseen solving | Sia 5-fold CV chose degree 3 (truth 3); pooled RMSE 0.320 vs degree 4: 0.324 — a near tie, reported as such |
| D7 | Experimental design | Design-quality measurement | LHS occupied 11/16 grid cells vs 9/16 for one random draw; 2³ factorial main-effects design rank 4/4 (estimable). One seed each |
| D8 | Unseen synthetic system | Unseen solving | Logistic-map r recovered: r̂=3.70058 vs truth 3.7 (error 5.8e-04, obs. noise sd 0.001); fresh-trajectory one-step RMSE 1.1e-04. Model *family* was given; family identification not tested |
| D9 | Symbolic negative control | **Negative result (kept)** | Pure noise: train R²=0.0976, **held-out R²=−0.0918** → no relationship claimed. This is the gate that stops noise being reported as discovery |
| D10 | Discrete optimization | Known-answer | Exact DP = withheld brute-force optimum = 166; greedy also reached 166 on this instance (gap 0, reported not hidden) |

Total runtime ≈ 9.1 s, dominated by D2 symbolic regression (6.2 s).

## What this does and does not show

- Shows: deterministic instruments + host computation recover withheld
  synthetic structure, find exact counterexamples, select models/designs
  measurably, and — critically — refuse a discovery claim on noise (D9)
  and label an inconclusive search as inconclusive (D1).
- Does not show: novel discovery, real-world scientific discovery, or
  host-agent (LLM) discovery behaviour. Symbolic regression approximated
  but did not recover the exact law (D2 partial) — the weakest result and
  the honest headline for that instrument.

## Blocked / not run (labeled, not faked)

- **Verified novel discovery**: blocked by construction — needs a real
  open problem, literature verification, and independent replication.
- **Replication**: no independent dataset/method replication was run.
- **Host-agent LLM discovery trials**: blocked (no paid model authorized);
  these are scripted deterministic solvers, not agent behaviour.
- **Error rates** (Type-I, selection accuracy over many seeds): single
  seeded trials only; rates would need a multi-seed study.
- **Model-family identification** for unseen systems (D8 gave the family).
