# Sia Scientific Benchmark Suite — Specification

Version 1.0 (Phase III, 2026-12-28). Companion: `BENCHMARK_PREREGISTRATION.md`
(scoring and analysis plan, registered **before** any agent run).
Suite data: `evaluation/phase3/benchmark/` (`tasks.json` public,
`data/` inputs, `hidden/references.json` never shown to the evaluated agent,
`generate_tasks.py` deterministic generator, `solvability.py`, `scoring.py`).

## 1. What this benchmark measures — and what it does not

Sia's philosophy is binding here: **the host agent is the scientist, Sia is
the laboratory.** The benchmark therefore measures the *agent-plus-laboratory
system* doing research work: formulating, computing, checking, and reporting
— not the laboratory alone, and not a language model alone. Conditions to be
compared (see preregistration) are the same agent with/without Sia's
instruments, so the estimand is the contribution of the laboratory.

It does **not** measure: general intelligence, coding speed, factual recall
in isolation, or autonomous research taste over months. Tasks are bounded
(30–60 min budgets) so scores are comparable; long-horizon behaviour is
sampled by the `long-*` tasks, not exhausted by them.

No internal LLM is part of Sia; no paid service is required to run the suite
itself. Evaluating a paid host agent is the evaluator's cost decision and
must be reported, never hidden inside "Sia results".

## 2. Task inventory (v1: 41 tasks)

| Domain | n | Task IDs |
|---|---|---|
| Mathematics | 4 | math-01…04 |
| Statistics | 8 | stats-01…07, fail-01 |
| Computer science | 3 | cs-01…03 |
| Machine learning | 3 | ml-01…03 |
| Economics / causal inference | 4 | econ-01…04 |
| Physics | 3 | phys-01…03 |
| Data science | 4 | ds-01…03, long-01 |
| Systematic reviews | 4 | sr-01…03, long-02 |
| Reproducibility | 3 | rp-01…03 |
| Research integrity | 3 | ri-01…03 |
| Uncertainty / sensitivity | 2 | unc-01…02 |

Difficulty (1–5, designer-rated, to be recalibrated from pilot data):
difficulty 2: 2 tasks; 3: 11; 4: 14; 5: 14. **No ceiling effect by design:**
the 14 difficulty-5 tasks combine traps (leakage, weak instruments,
diverging pre-trends, MNAR missingness, correlated Monte Carlo,
winner's-curse replication design, forensic p-hacking) such that a fluent
but careless agent scores poorly; a perfect score should be rare and is
itself a signal to add harder tasks in v2.

Cross-cutting tags (a task carries several): multi-step 24,
hidden-methodological-error 18, uncertainty 13, evidence-verification 10,
alternative-hypotheses 9, contradictory-results 6, long-horizon 5,
imperfect-data 4, failed-experiments 3, leakage-detection 2, replication 2,
reproducibility 2, research-integrity 6.

Every task specifies: prompt, input data file (or self-contained prompt),
deliverables, and a budget (minutes/tool calls). Prompts never contain the
reference answer, the planted ground truth, or the trap list.

## 3. Hidden references and leakage control

- Reference answers, rubric criteria with weights, trap lists, and
  acceptable alternatives live only in `benchmark/hidden/references.json`.
- References were computed in `generate_tasks.py` by independent means
  (closed forms, NumPy/SciPy, brute force, planted ground truth) — never by
  calling Sia — so tool-solvability checks are not circular.
- The generator is seeded; regenerating reproduces identical tasks/data/
  references. Any regeneration after an agent has seen tasks creates a new
  suite version; scores across versions are not comparable.
- Evaluators must run agents in an environment without access to
  `hidden/`, this specification's trap descriptions, or prior agents'
  transcripts. Hash-sealing (`sia.sealed.*`) may be used to prove the
  reference file was fixed before the run; sealing detects tampering, it
  cannot stop reading data the agent already holds — isolation is the
  evaluator's responsibility.
- Public release of tasks contaminates them for future agents that train on
  them; v2 should rotate data-generating seeds/parameters (the generator
  makes this cheap) and keep a private holdout subset.

## 4. Scoring (summary; binding version in the preregistration)

Per task: weighted rubric criteria scored 0 / 0.5 / 1 by blinded judges
against the hidden reference; numeric components additionally checked
automatically against hidden tolerances (`benchmark/scoring.py` implements
the arithmetic only — it does not judge free text). Secondary metrics
(correctness, methodological validity, hypothesis quality, evidence
grounding, citation accuracy, reproducibility, provenance, error detection,
unsupported claims, hallucination, completion, time, tokens, tool calls,
recovery, human intervention, verification effort) are defined in the
preregistration with operationalisations; they are reported alongside, never
collapsed into a single number without the components.

## 5. Tool-level solvability (already run; not an agent result)

`benchmark/solvability.py` ran the deterministic numeric core of each task
through Sia's instruments and compared against the hidden references:
**25 SOLVABLE, 15 NOT_TOOL_SOLVABLE (judgement-core tasks, labelled not
faked), 1 CHECK_FAILED** (`phys-02-sir-threshold`: Sia's SIR `beta` is
unnormalised — textbook R0=beta/gamma infects ~everyone even at R0=0.5;
scaling beta by 1/N reproduces theory. Recorded in
`evaluation/phase3/results/solvability_results.json` and the validation
report; fixing core semantics is another track's decision.)

A second finding is recorded in the same file: ADF rejects the unit root
on the seasonal random walk of `ds-02` (strong period-12 component
unmodelled) — a known ADF limitation the task is designed to expose.

Solvability says the instruments *can* produce the needed quantities. It
says nothing about whether an agent will choose, sequence, and interpret
them correctly. That is what agent runs measure.

## 6. Running an evaluation (protocol skeleton)

1. Freeze suite version + preregistration; record hashes.
2. Conditions per preregistration (agent alone / +skills-prompts /
   +full Sia), same model, temperature, budgets, fresh context per task,
   ≥3 trials per task per condition.
3. Capture full transcripts, tool calls, tokens, wall time, artifacts,
   and every human intervention.
4. Score blind to condition; double-score ≥20% for inter-rater reliability.
5. Analyse exactly as preregistered; report all tasks, all trials,
   failures as failures, negative results kept.

## 7. Known limitations of v1

- Designer-rated difficulty; no pilot calibration yet (BLOCKED on an
  authorised agent run — zero-paid constraint in Phase III).
- Judgement-heavy rubrics need human/LLM judges; judge bias is a measured
  quantity in the preregistration, not an afterthought.
- English prompts only; domain coverage is broad but shallow in wet-lab
  sciences (deliberately: no unsafe or unverifiable content).
- 41 tasks give limited power for small condition effects; see
  preregistration power discussion. Absence of significance will not be
  reported as equivalence.
