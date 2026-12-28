# Utility metrics — Sia 1.0 final evaluation (measured 2026-12-28)

All numbers below come from executed runs in this directory. Tokens are
**not estimable** from inside the agent (missing, never zero). Monetary
cost $0 (no paid models/services). Human interventions during runs: 0.

## Pilot A–E (5 families × 5 conditions, isomorphic variants, n=1/cell)

Attempt 1 (kept, `pilot/pilot_results_attempt1.json`): A 5/5, B 5/5,
C 4/5, D 4/5, E 4/5 within tolerance — the 3 failures were Sobol
result-shape parsing (`KeyError: 'x3'`) in the agent-authored solver,
plus silent hand-computation fallbacks for meta/BH result keys.
Recovery: inspected actual tool result shapes, fixed parsers, reran.

Attempt 2 (`pilot/pilot_results.json`): **25/25 completed, 25/25 within
tolerance in every condition — a ceiling effect. The pilot does not
discriminate conditions and estimates no causal effect of Sia.**

| cond | within tol | tool calls | solver runtime s | unsupported claims /15 | artifact completeness |
|---|---|---|---|---|---|
| A native | 5/5 | 0 | 0.0011 | 10 | 0.143 |
| B guidance only | 5/5 | 0 | 0.0004 | 5 | 0.429 |
| C tools only | 5/5 | 4 | 6.65 | 10 | 0.257 |
| D full Sia | 5/5 | 4 | 6.22 | 0 | 0.829 |
| E full + verification | 5/5 | 14 | 7.39 | 0 | 0.971 |

Reading, honestly:
- Runtime is solver-script time only (excludes agent reasoning time,
  which was not measurable per condition). On these easy families the
  tools are ~4 orders of magnitude slower than hand computation, driven
  by Sobol sampling (8192 base samples). That is a real utility cost.
- Unsupported-claim and artifact-completeness differences are
  **structural by condition design** (D/E record hashes/checklists,
  A/C do not), not observed behaviour differences.
- Mean absolute errors are not comparable across conditions because
  variants differ (different true ATEs etc.); within-tolerance is the
  comparable pilot outcome, and it ceilings.
- E verification: second-method agreement within 0.05 on 4/5 families;
  causal ATE differed by 0.053 (AIPW 1.539 vs OLS 1.485, truth 1.4) —
  flagged, not hidden. Both were within the 0.35 tolerance vs truth.
- Simpson family: no Sia standardisation tool was invoked in C/D/E
  (host-side computation) — a tool-coverage gap, recorded in run extras.

## Provenance benchmark (rerun)
Sia bundle 10/10 rubric, tamper detection 8/8, cause 8/8;
conventional 5/10, 6/8, cause 4/8; conventional+hashes 9/10, 8/8, 8/8.
Clean-bundle false positives 0 in all arms. Audit times ~0.0005–0.0009 s
(no speed claim). Hash vs prior snapshot differs only in timing fields
and bundle size 7365→7366 B. Active ingredient remains hashes, not format.

## Sealed evaluation (rerun)
15/15 tamper/failure scenarios as expected (incl. the known non-goal:
same-OS-user direct file read). Unit tests 17/17 OK via unittest
(pytest not installed in this environment — recorded, not worked around
by installing). Result hash differs from snapshot in timestamps/pids/
signatures only.

## Case studies (10 rerun)
10/10 exit 0, total 43.21 s. Results hash-identical to snapshot: 7/10.
Non-identical, diagnosed against the untouched base copy:
- 05 algorithm optimization: timing fields only (timing exponent
  2.20→2.24 under load; exact-count exponent unchanged 2.00).
- demo5 sealed: timestamps, activity ids, manifest hash only.
- BCG Track B: stable across two reruns here, but differs from snapshot:
  sia_version 0.2.0→0.3.0 and small numeric drift (meta-regression
  slope vs published 0.00070→0.00117; DL estimate drift ~1e-16).
  Kept as a negative/version-drift result.

## Ablations (rerun + extension)
Rerun A1–A7: results hash **identical** to snapshot
(A1 full −0.049, naive −1.331, mediator −0.383; A3 3/3; A4 tamper
detected). Preregistered 20-seed A1 extension: full −0.069 (sd 0.040),
naive −1.367 (sd 0.106), mediator −0.351 (sd 0.096). First-10 means
reproduce the original exactly. Agent-level skill/prompt ablation:
still Not Yet Tested beyond the descriptive pilot contrasts.
