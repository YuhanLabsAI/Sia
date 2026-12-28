# Track B Summary — Remaining Validation (2026-12-28)

Free host agent as scientist, Sia 0.2.0 as laboratory. **Total cost:
USD 0. No paid model/API/service used anywhere.** Local files only;
nothing pushed or merged.

## 1. Real-agent end-to-end study — DONE

BCG vaccine meta-analysis, Colditz et al. (1994), 13 real trials,
357,347 participants, data transcribed 2026-12-28 from the metafor
project's van Houwelingen et al. (2002) replication table.
SDK + CLI + MCP interfaces (identical result hash on all three).
FE log OR −0.436139 vs published −0.4361; Q 163.164915 vs 163.1649;
I² 92.645% vs 92.65%; RE_DL −0.747392 (published ML −0.7420, estimator
difference quantified); latitude slope −0.031998/degree (published ML
−0.0327); sealed holdout MSE 0.511718 vs pooled-mean baseline 0.789979
(n = 4 caveat stated); full-script wall clock 2.397 s / 2.745 s on two
runs; canonical results byte-identical across reruns
(sha256 c9df94ae…). Report: `BCG_STUDY_REPORT.md`.

## 2. Behavioral evaluation A/B/C — DONE (free agent), ceiling effect

8 matched task types × 3 baselines, isomorphic variants, references
hash-sealed before solving, answers hash-locked before scoring,
`harness.score()` unchanged. **A = B = C = 0.950 mean total, 8/8 within
tolerance, 0 unsupported claims.** No behavioral difference detectable
for this agent on these tasks; scripted-proxy gaps do not predict
real-agent behaviour. Not blinded (designer = solver), n = 1, sequential
order — limitations stated in full. Baseline D remains BLOCKED.
Report: `BEHAVIORAL_EVALUATION_REPORT.md`.

## 3. Algorithm correctness spot-verification — DONE, 41/41

Fresh seeds. Meta-pool vs hand: error 0.0 on FE/Q/tau²_DL/RE_DL/I².
Power vs independent SciPy noncentral-t: max error 6.47e-10; vs
published 0.8015: 4.04e-05. Sobol vs Ishigami analytic: worst-index
error 0.042097 at base 4096, 0.016806 at base 16384 (seed 12345).
DiD/IV/AIPW known-effect recovery, 3 fresh seeds each: all within
tolerance, all CIs contain truth. Sealed tamper: 6/6 cases correct
including both refusal paths. Factorial interaction exact.
Report: `ALGORITHM_VERIFICATION_REPORT.md`.

## 4. GPU scheduling — detection/negotiation verified, no GPU present

`gpu_detected: false` (truthful: no device, no driver tooling);
GPU-required fit check refuses with `does_not_fit` + negotiation option;
CPU parallel/budget planning behaves as documented; claim audit over all
Track B outputs finds no affirmative accelerator-compatibility claim —
every mention is an explicit disclaimer. GPU execution remains
unvalidated. Report: `GPU_SCHEDULING_REPORT.md`.

## Findings for the paper / backlog (honest defects observed)

1. Sia returns `p_value: 0.0` underflow for extreme z/Q statistics —
   must not be reported literally.
2. Sobol first-order indices are unclipped (S1(x3) = −0.039 at base
   4096 vs analytic 0) — sampling noise, should be labelled as such.
3. DL-only meta-analysis: tau²/R² differ from ML/REML references by
   estimator (quantified in the BCG report); REML not implemented.
4. `fit_check` negotiation wording for GPU ("reduce gpu to <= False")
   is cosmetically broken though semantically correct.
5. Behavioral tasks saturate for a code-writing agent; discriminating
   behavioral evidence needs harder tasks, more agents/trials, blinding.

## Artifacts

All under `evaluation/trackb/` (scripts, data, results JSON, SVG plots,
reports, `behavioral/` task/answer/lock/score files). Hashes:
`MANIFEST.sha256` in this directory.
