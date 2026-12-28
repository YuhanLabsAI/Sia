# Sia 1.0 Final Evaluation — Preregistration

Registered 2026-12-28 (Africa/Cairo), **before** the pilot runs, case-study
reruns, provenance/sealed reruns and ablation reruns reported in
`FINAL_EVALUATION_REPORT.md`. Base: copy of `sia-clean/phase-iii` at
`~/workspace/sia-1.0/work-eval/` (616 files at copy time). No paid models.
Negative results are kept. Any deviation is labelled in the final report.

## 1. Benchmark suite v2 (harder)

- 24 new tasks, difficulty 4 (8) / 5 (16) on the v1 1–5 designer scale,
  all multi-step with at least two compounding traps (v1 had 14/41 at
  difficulty 5 and 2 at difficulty 2; v2 has none below 4).
- Public part: `benchmark_v2/tasks.json` + `benchmark_v2/data/` only.
- Hidden part, physically separated: `benchmark_v2/hidden/references.json`
  (numeric references + tolerances, weighted rubric, trap lists) and
  `benchmark_v2/generate_tasks.py` (evaluator-only: it contains planted
  truths; it must never be shown to an evaluated agent).
- References computed by closed forms / NumPy / planted ground truth in the
  generator — never by calling Sia (no circularity).
- Integrity: SHA-256 manifest `benchmark_v2/MANIFEST.sha256` over public
  tasks, data, hidden references and this preregistration, written at
  generation time. Sealing detects later tampering; it cannot stop an
  agent that already holds the files from reading them — isolation is the
  evaluator's job.
- Scoring: `benchmark_v2/scoring.py` implements rubric arithmetic and
  numeric tolerance checks only; it does not judge free text.

## 2. Pilot: real-agent conditions A–E (feasibility, not efficacy)

One host agent (one host agent; same agent for all
conditions, no paid model, $0 marginal cost), acting under five
self-imposed, script-enforced condition constraints:

- **A** native only: plain Python/NumPy, no Sia skills/prompts/tools.
- **B** guidance only: Sia skill checklists applied, toolkit disabled
  (no `import sia`).
- **C** tools only: Sia SDK tools, no skill/prompt guidance.
- **D** full Sia: skills + tools + provenance recording.
- **E** full Sia + independent verification pass (recompute by a second
  method, evidence audit, sealed answer hash before scoring).

Design: 5 task families × 5 conditions = 25 runs. Each condition gets an
**isomorphic variant** (different seed/parameters, same structure and
trap) so exact answers cannot be carried across conditions; method
transfer and order effects remain and are disclosed. n=1 per cell, single
agent, sequential, designer = solver, scorer = deterministic tolerance
check against hidden variant references after answer files are hashed.
**This pilot estimates feasibility and utility metrics only. It cannot
estimate a causal effect of Sia** (no independent trials, no blinding,
ceiling effects expected); any A–E score differences are descriptive.
Confirmatory design remains `BENCHMARK_PREREGISTRATION.md` (≥3 trials ×
41 tasks × conditions, blinded judges) and is BLOCKED without an
authorised host-model budget / independent agents.

Primary pilot outcomes (utility): completion, correctness vs hidden
tolerance, wall time of solver scripts, tool calls (counted in run logs),
artifact/provenance completeness, unsupported claims (claims in answer
files without an evidence field), errors encountered and recovery,
human interventions (0 by construction — recorded, not assumed),
monetary cost ($0), tokens (**not estimable** from inside the agent;
reported as missing, never as zero).

## 3. Provenance benchmark (rerun)

Rerun `evaluation/phase3/provenance/run_provenance.py` unchanged; compare
`results.json` with the pre-rerun snapshot hash. Report detection/cause
per arm, audit completeness, reproduction, cost. Format-neutrality arm
(conventional + hashes) retained.

## 4. Sealed evaluation (rerun)

Rerun `evaluation/phase3/sealed/run_tamper_experiments.py` and its test
file; report every scenario outcome, including failures, vs snapshot.

## 5. Ten case studies (rerun)

The 8 Phase III cross-domain studies (`studies/phase3/01…08`) +
demonstration 5 (controlled comparison, sealed) + Track B BCG study.
Snapshot hashes before rerun (`prior_results_snapshot.json`); rerun each
unchanged; compare headline/results hashes after; record exit code, wall
time, and any numeric drift. A rerun that overwrites its own artifacts is
compared against the snapshot, not against itself.

## 6. Ablations (rerun + extension)

Rerun tool-level ablations A1–A7 unchanged. Extension, preregistered here:
A1 causal ablation extended to 20 seeds (from 10) with the same estimand,
reported alongside, not replacing, the original. Agent-level ablations
remain Not Yet Tested except the descriptive A–E pilot contrasts above.

## 7. Interpretation rules

- Ceiling / null pilot differences = "pilot cannot discriminate", never
  "Sia does not help" and never "Sia helps".
- Structural ablations (provenance/graphs/sealed) quantify information
  loss by construction, not behaviour.
- Failures, drift, and blocked items are reported in the headline table,
  not footnotes.
