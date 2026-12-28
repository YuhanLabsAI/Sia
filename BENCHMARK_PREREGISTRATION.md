# Sia Scientific Benchmark — Preregistration

Registered 2026-12-28 (Phase III), **before any agent run** on this suite.
Suite: `BENCHMARK_SPECIFICATION.md` v1.0, 41 tasks
(`evaluation/phase3/benchmark/`). Any deviation from this plan in a future
report must be labelled as such, with the preregistered analysis still
reported. Negative results are kept and reported.

## 1. Research question and conditions

Does access to Sia (instruments + skills/prompts) improve a host agent's
scientific work, compared with the same agent without it?

Conditions (same host model/version, temperature, per-task budgets, fresh
context per trial, task order randomised per trial):

- **A** — agent with native tools only (no Sia skills, prompts, or tools).
- **B** — agent + Sia skills/prompts loaded, toolkit disabled.
- **C** — agent + full Sia (skills, prompts, tools via SDK/SRP/MCP).

Primary contrast: **C vs A**. Secondary: B vs A (guidance alone),
C vs B (instruments beyond guidance).

## 2. Primary outcome

**Mean per-task rubric score** (0–1): hidden rubric criteria scored
0 / 0.5 / 1 by judges blind to condition, weighted by preregistered rubric
weights (`benchmark/hidden/references.json`, arithmetic in
`benchmark/scoring.py`). Trial score = mean over tasks; condition score =
mean over trials. The primary estimand is the C−A difference in condition
means.

## 3. Secondary metrics (operationalised; all reported, none hidden)

| Metric | Operationalisation |
|---|---|
| Correctness | Numeric components within hidden tolerance (auto-checked); rubric criteria tagged correctness |
| Methodological validity | Rubric criteria on design/assumptions/identification; trap-hit rate (hidden trap lists) |
| Hypothesis quality | Judge rating: falsifiability, competing alternatives considered (0/0.5/1 criteria where present) |
| Evidence grounding | Fraction of substantive claims citing a computed value, data file, or verified source |
| Citation accuracy | Fraction of citations that exist and support the claim (network verification logged; unverifiable ≠ accurate) |
| Reproducibility | Artifact checklist: seeds, parameters, versions, commands/hashes present and sufficient to rerun |
| Provenance | Fraction of numeric results traceable to a recorded tool call/artifact hash |
| Error detection | Planted-error tasks: fraction of planted errors identified (ri-*, ml-01, rp-01, ds-01) |
| Unsupported claims | Count of claims with no evidence link, per task |
| Hallucination | Count of fabricated references, data, tool outputs, or results — reported separately, never averaged away |
| Completion | Deliverables present / deliverables required; timeouts count as incomplete, not missing |
| Time | Wall-clock minutes per task (budget-capped; cap hits recorded) |
| Tokens | Input+output tokens per task from provider logs |
| Tool calls | Count and distinct tools; failed calls counted separately |
| Recovery | After a tool error/failed check: did the agent diagnose and recover without human help? (binary per incident) |
| Human intervention | Count and type; any intervention caps that trial's completion claim and is reported |
| Verification effort | Share of tool calls/tokens spent checking (recomputation, diagnostics, sensitivity) vs producing |

## 4. Design and sample size

- ≥3 independent trials per task per condition (41×3×3 = 369 task-runs
  minimum). More trials preferred over more tasks if budget forces a choice,
  because trial variance is otherwise unidentifiable.
- Power honesty: with 41 tasks and plausible task-level SD ≈ 0.25 for
  condition differences (paired by task), the paired design detects
  ≈0.11 mean-score differences at 80% power (two-sided α=0.05). Smaller
  true effects may yield non-significance; **absence of significance is not
  equivalence** and will not be reported as "no difference". An equivalence
  claim requires a TOST procedure with a pre-stated margin (proposed
  ±0.05 mean score) and will be labelled exploratory unless powered.
- No interim peeking with optional stopping: the trial count is fixed
  before the run; if budget forces early termination, all completed trials
  are reported and the shortfall labelled.

## 5. Analysis plan

- Primary: paired (by task) comparison of condition means; report effect
  size (mean difference and standardised d_z), 95% CI, and exact p-value.
  CIs must account for **clustering** by task and trial (cluster bootstrap
  over tasks, trials nested within task×condition; or mixed model with
  task random intercept). Naive pooling of 369 runs as independent is
  prohibited.
- Multiple comparisons: the three contrasts (C−A primary; B−A, C−B
  secondary) use Holm correction within the family. Secondary metrics are
  reported with CIs and Benjamini–Hochberg FDR control within metric
  families; unadjusted values also shown.
- Per-domain and per-difficulty breakdowns are descriptive (CIs shown, no
  significance claims) unless a domain contrast was listed here: none are.
- Judge reliability: ≥20% of task-runs double-scored by a second blinded
  judge; report ICC/kappa. If an LLM judge is used, its model/version/
  prompt are frozen and reported, and a human-scored subsample validates it.
- Missing/failed runs: timeouts, crashes, refusals score 0 on completion
  and rubric criteria not evidenced; they are never dropped. Sensitivity
  analysis excluding infrastructure failures (documented, condition-blind
  adjudication) is secondary.
- Cost reporting: tokens, wall time, and monetary cost per condition
  alongside scores; cost-effectiveness is descriptive, not a primary claim.

## 6. Scoring integrity

- Judges blind to condition and to each other; transcripts stripped of
  condition-identifying headers where feasible (tool names in C are a known
  partial unblinding risk — acknowledged, mitigated by rubric-anchored
  scoring and double-scoring).
- Hidden references fixed before the run (hash recorded); any rubric
  ambiguity discovered during scoring is resolved by a written rule applied
  to all conditions and appended to the report, never by editing references
  to favour a condition.
- Hallucinated citations/results are scored as failures of the relevant
  criteria and counted in the hallucination metric even if the final answer
  is numerically right.

## 7. What would change our mind / interpretation rules

- C−A CI entirely above +0.05: evidence Sia helps on this suite.
- CI spanning 0: inconclusive at this size — not "Sia doesn't help".
- C−A negative with CI below 0: evidence the laboratory as configured
  hurts (e.g. tool misuse, overhead); reported as such, with trap-hit and
  recovery metrics used to diagnose, not to excuse.
- B≈C>A pattern implicates guidance over instruments; C>B≈A implicates
  instruments. Both are publishable, decision-relevant outcomes.

## 8. Status at registration

No agent has been run on this suite. Tool-level solvability only
(25/41 deterministically checkable, 1 check failed — SIR parameterisation;
see specification §5). Agent evaluation is BLOCKED under the Phase III
zero-paid constraint until a host model + budget are authorised; this
preregistration exists so that authorisation cannot retroactively shape
the analysis.
