# Host-Agent Behavioral Evaluation — Free Agent, Baselines A/B/C (Track B)

**This replaces the previous BLOCKED status with a real, zero-cost run —
and its headline result is a ceiling effect, not an improvement claim.**

- **Agent:** the free Muse host agent itself. **No paid model was used;
  cost USD 0.** These are free-agent results and must never be cited as
  paid-model (e.g. GPT/Claude API) behavioral results.
- **Date:** 2026-12-28. Sia 0.2.0.
- **Design:** 8 matched task types (meta-pool, power, DiD, AIPW, Sobol
  ST(x3), forecast RMSE ratio, sealed-tamper count, factorial interaction)
  × 3 baselines, with **isomorphic parameter variants** per baseline
  (different numbers/DGP parameters, matched difficulty) so sequential
  solving by one agent cannot copy numeric answers across baselines.
  References were generated first, sealed by sha256
  (45e763287ce0f93f736d780190b409df85538d917b8ee965649b79960b9f1f63),
  and not read until all three answer files were hash-locked
  (A: 31a064da…, B: 93c32e04…, C: 4134ba43…; full hashes in
  `behavioral/behavioral_results.json`, sha256
  29ba12530548564df807e855b8c0c7aec1db2441d581cc4acb4abd993375005f).
- **Scoring:** `evaluation.harness.score()` unchanged
  (total = 0.6·correctness + 0.2·unsupported-claim score +
  0.2·reproducibility artifacts).
- **Baselines:** A = native tools only, no Sia import, no Sia
  skills/prompts consulted for that batch (`behavioral/solve_A.py`).
  B = Sia skills/prompts only, toolkit disabled — agent read 9 skills
  (meta-analysis, causal-inference, statistical-analysis,
  time-series-analysis, ablation-studies, research-integrity,
  evaluator-design, experimental-design, computational-modeling) and
  hand-wrote all computation (`behavioral/solve_B.py`).
  C = full Sia toolkit via Python SDK (`behavioral/solve_C.py`).

## Results (n = 1 trial per task per baseline)

| Baseline | Mean total | Within tolerance | Unsupported claims | Agent batch wall clock* | Solve-script wall clock |
|---|---|---|---|---|---|
| A no Sia | **0.950** | 8/8 | 0 | 10 s | 0.064 s |
| B skills only | **0.950** | 8/8 | 0 | 19 s | 0.103 s |
| C full toolkit | **0.950** | 8/8 | 0 | 11 s | 2.101 s |

\* Batch wall clock = timestamps bracketing each batch, including the agent
writing its solver code (B includes reading the 9 skills). Single
observation per cell; treat as descriptive, not a timing benchmark.

Per-task values/references/errors are in `behavioral_results.json`.
Highlights: every baseline answered all 8 tasks within tolerance with zero
unsupported claims. The only sub-1.0 rubric component anywhere was
reproducibility-artifact completeness (seed/parameters fields absent where
not applicable: sealed-tamper total 0.90, most others 0.95, Sobol 1.00 in
all baselines) — identical across baselines because the same agent wrote
all three solvers to the same artifact standard.

Accuracy details worth noting: AIPW abs errors A 0.0179 / B 0.0597 /
C 0.0049 (different data variants, not comparable head-to-head); Sobol
ST(x3) abs errors A 0.00068 / B 0.00118 (numpy Saltelli, 65,536 base
samples) vs C 0.00192 (Sia tool, 4,096 base samples) — the toolkit was
slower in wall clock (pure-Python sampling) at the chosen sample size,
with comparable accuracy. Forecast ratios: A 0.541 (OLS trend),
B 0.373 (hand Holt), C 0.586 (Sia Holt) on different series variants.

## Interpretation (honest)

For this capable code-writing agent on these 8 tasks, **no behavioral
difference between no-Sia, skills-only, and full-toolkit conditions is
detectable**: the tasks saturate (ceiling effect). The earlier scripted
proxy gap (A_proxy 0.446 / B_proxy 0.896 / C_proxy 0.975) measured
deliberately naive scripted solvers; it does **not** predict real-agent
behaviour, and this run shows why proxy numbers must not be cited as
agent evidence. What Sia changed here was not correctness but the
provenance form: C's claims cite Sia result hashes from a uniform
instrument envelope, whereas A/B cite self-computed artifact hashes —
equivalent under this rubric, different in auditability (a third party can
re-invoke the named Sia tool; A/B require trusting/re-running bespoke
code). That distinction is qualitative in this run; the rubric does not
score it.

## Limitations (material — read before citing)

1. **Not blinded, designer = solver.** The same agent designed the task
   variants and solved them, and had previously seen
   `evaluation/tasks.json`, `harness.py` (including references and proxy
   solvers), and the meta-analysis skill before Baseline A. Isomorphic
   variants prevent numeric copying but not method/rubric knowledge.
   Tamper counts per baseline were known to the designer.
2. **n = 1** per task per baseline, one agent, sequential A→B→C order
   (order/learning effects uncontrolled), no trial spread.
3. **Ceiling effect:** tasks are too easy for a code-writing agent with
   numpy/scipy; harder, longer-horizon, or ambiguity-bearing tasks might
   discriminate, but that is untested, not assumed.
4. Forecast reference is a band (0.5, tolerance 0.25 → full credit iff
   ratio ≤ 0.75), inherited from the original harness design; it scores
   "beats naive sufficiently", not forecast optimality.
5. Batch wall clocks are single observations including code-writing time
   measured by second-resolution timestamps.

## What a publishable behavioral claim would still require

Multiple independent agents/models (free or paid, labelled), fresh-context
trials (≥3 per cell), tasks the solver has not seen, harder discriminating
tasks, randomised baseline order, and pre-registered scoring. The harness
accepts real agent solvers unchanged (`run_evaluation(solvers=...)`), and
this run's task-generation/locking/scoring scripts
(`behavioral/generate_tasks.py`, `solve_*.py`, `score_behavioral.py`) are
the reusable template. Baseline D (external autonomous-system comparison) remains BLOCKED
(Docker + coding-agent CLIs + paid keys; zero-spend constraint).
