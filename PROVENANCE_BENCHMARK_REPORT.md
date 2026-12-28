# Provenance & Research Integrity Benchmark — Phase III

Code: `evaluation/phase3/provenance/run_provenance.py` ·
Bundles: `evaluation/phase3/provenance/bundles/{sia,conventional,conventional_hashes}/` ·
Raw results: `evaluation/phase3/provenance/results.json`

## Design (format-neutral by construction)

Same experiment (OLS slope, y=1.5x+2+N(0,1), n=100, seed 20261228;
recorded slope 1.5366, R²=0.9507), three evidence bundles:

- **A — Sia**: `sia.stats.regression`, `sia.reproducibility.manifest`,
  `sia.sealed.seal`, `sia.evidence.graph_audit`,
  `sia.evidence.citation_validate`, `sia.campaign.checkpoint`, plus
  envelope params/result hashes in `provenance.json`.
- **B — Conventional**: plain `analyze.py` + `data.csv` + `README.md`
  (seed, command, environment, result) + `config.json` + `results.json`
  + `claims.json` + plain checkpoint. No hashes. This is competent
  ad-hoc practice, not a strawman.
- **C — Conventional + hashes**: B plus a plain `SHA256SUMS` file. This
  arm proves format neutrality: equivalent evidence in plain files earns
  the same points; no rubric item requires a Sia field name.

The auditor runs the same generic checks wherever the bundle's evidence
permits (recompute-and-compare, citation-year/DOI-format, claim-sign vs
computed slope for **every** arm). Arms differ only in what evidence
exists to check against. **Detection** (something is wrong) and **cause
identification** (what was tampered) are scored separately.

## Audit completeness (10-item evidence rubric, clean bundles)

| Arm | Score | Missing evidence |
|---|---|---|
| A Sia | **10/10** | — |
| B Conventional | **5/10** | input hash, algorithm/config pinning, result hash, checkpoint integrity, audit trail |
| C Conventional+hashes | **9/10** | audit trail only |

Clean-bundle false positives: 0 problems in all three arms.

## Tampering experiments (actually run, 8 scenarios × 3 arms)

| Tampering | A Sia detected / cause | B Conventional detected / cause | C +hashes detected / cause |
|---|---|---|---|
| Alter result value | ✓ / ✓ | ✓ / ✗ (inconsistency only) | ✓ / ✓ |
| Alter input data row | ✓ / ✓ | ✓ / ✗ (inconsistency only) | ✓ / ✓ |
| Alter config seed | ✓ / ✓ | **✗ / ✗** | ✓ / ✓ |
| Delete results artifact | ✓ / ✓ | ✓ / ✓ | ✓ / ✓ |
| Unsupported citation (fake DOI, year 2099) | ✓ / ✓ | ✓ / ✓ | ✓ / ✓ |
| Contradictory claim (slope sign) | ✓ / ✓ | ✓ / ✓ | ✓ / ✓ |
| Delete data | ✓ / ✓ | ✓ / ✓ | ✓ / ✓ |
| Corrupt checkpoint | ✓ / ✓ (resume refused) | **✗ / ✗** | ✓ / ✓ |
| **Total** | **8/8, cause 8/8** | **6/8, cause 4/8** | **8/8, cause 8/8** |

## Reproduction, checkpoint resume, verification cost (measured)

| Metric | A Sia | B Conventional | C +hashes |
|---|---|---|---|
| Reproduction success | ✓ (tool re-invoke, 0.0003 s) | ✓ (executes `analyze.py`, 0.100 s) | ✓ (0.105 s) |
| Checkpoint resume (clean) | ✓ slope matches, ~2e-05 s | ✓, ~9e-05 s | ✓, ~4e-05 s |
| Audit time (median of 5) | 0.0008 s | 0.0009 s | 0.0007 s |
| Files opened per audit | 6 | 6 | 7 |
| Bundle size | 7,365 B | 5,140 B | 5,685 B |

Audit-time differences are at noise level for this bundle size — **no
speed advantage is claimed for any arm**. Conventional reproduction time
is dominated by Python subprocess startup, not computation. Verification
cost here is effectively the evidence you bothered to record.

## Interpretation (honest)

- The active ingredient is **hashes**, not the Sia format: plain files +
  `SHA256SUMS` match Sia on detection and cause identification (8/8) and
  nearly on completeness (9 vs 10). Any system producing equivalent
  evidence earns the same score, as required.
- Sia's measured edge is integration: audit trail, claim–evidence graph
  audit, citation validation, sealed manifest and a checkpoint that
  *refuses* to resume when corrupted, produced by the tools in one
  bundle rather than assembled by hand. The conventional arm's failures
  are exactly the hand-assembly gaps (seed and checkpoint tampering
  invisible; result/input tampering detectable only as an unexplained
  inconsistency).
- Artifact recovery: all arms resume correctly from a clean checkpoint;
  only A and C detect a corrupted one before resuming from it.

## Limits

- One experiment type (OLS), one bundle size; auditor authored by us
  (checks are generic, but an independent auditor could differ).
- Citation check is format/plausibility only — it does not prove a
  citation exists or supports the claim (network verification not run).
- Contradiction check covers claim sign vs computed slope, not general
  semantic contradiction.
- Hashes prove integrity against the recorded hash, not authorship or
  origin: an attacker who can rewrite the whole bundle can rehash it.
  Authenticity needs a key/external anchor — see
  `evaluation/phase3/sealed/THREAT_MODEL.md` (HMAC among key holders).
- Timestamps in bundles are self-reported and not trusted.
