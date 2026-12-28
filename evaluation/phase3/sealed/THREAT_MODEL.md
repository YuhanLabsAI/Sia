# Sealed Evaluation — Threat Model & Guarantees (Phase III)

Implementation: `sealed_eval.py` + `evaluator_worker.py` (stdlib only,
zero paid, no internal LLM). Tests: `test_sealed_eval.py` (17 tests).
Tamper experiments: `run_tamper_experiments.py` → `tamper_results.json`
(15/15 scenarios behaved as expected, including the documented non-goal).

This hardens the Phase II sealed tools (`sia.sealed.*`, hash-pinning in
one process) with: signed manifests, an append-only hash-chained audit
log with a signed head, role policy + filesystem permissions, blinding
commitments, leakage scanning, an evaluation-count cap, and final
evaluation in an independent child process with a scrubbed environment
and resource limits.

## Five different things — do not conflate them

| Property | Provided? | Mechanism / limit |
|---|---|---|
| **Tamper-evidence** | Yes | SHA-256 of evaluator code, dev/final datasets, manifest; hash-chained audit log. Editing/deleting/reordering audit entries breaks the chain. Tail truncation is detected **only** against a signed head held outside the bundle |
| **Cryptographic authenticity** | Among key holders only | HMAC-SHA256 manifest/receipt/audit-head signatures. Symmetric: anyone with the key can forge. Not a public-key signature; proves nothing to non-key-holders. Keys live outside the bundle (0o600 files), never inside it |
| **Access control** | API + permission level | Role policy (dev cannot read final or run final evaluation; only evaluator evaluates; only auditor overrides the cap) + `final/` 0o700, final data 0o600. **Does not stop a process running as the same OS user reading the file directly** (demonstrated in experiments) |
| **Isolation** | Process separation only | Metric computed in a child process, scrubbed env (signing secret verified absent), CPU/memory rlimits, timeout, cwd = bundle. The child is **not a sandbox**: same user, can read other files if its code is malicious — hence evaluator code is hash-pinned in the signed manifest and re-verified by parent *and* worker before running. No network isolation is enforced |
| **Blinding** | Partial | Dev-visible manifest contains dev ids, final count, and HMAC commitments of final ids (salt evaluator-side) — never final ids/targets. Final data itself is plaintext on disk (permissions only): **no confidentiality/encryption** |

## Threats addressed (tested)

Tampered final dataset / manifest / evaluator code; forged signature
(wrong key); edited, deleted, or reordered audit entries; audit tail
truncation vs signed head; dev-role final access or evaluation;
dev/final split overlap; repeated final evaluation (peeking) beyond the
cap without a logged auditor override; dev-phase final access recorded
in the audit log; verbatim leakage of final ids/targets into dev
artifacts; secret leakage into the worker environment; missing
predictions failing loudly and being audit-logged.

## Threats NOT addressed (stated, not implied away)

- Same-OS-user / root attacker reading or rewriting everything,
  including keys if they can read the key files. Real isolation needs
  separate OS users, containers, or a separate host — not created here.
- Key compromise or a malicious key holder (HMAC forgery is then trivial).
- Encoded/derived leakage (leakage scan catches verbatim ids/targets and
  6-decimal rounding only), side channels, timing, or memorisation by a
  human/agent who legitimately saw final data elsewhere.
- Confidentiality of final data at rest (plaintext + permissions).
- Trusted time: timestamps are self-reported; no external timestamping.
- Availability/DoS beyond worker timeout and rlimits.
- Statistical validity: sealing prevents peeking/tampering; it does not
  make the metric, split, or conclusions scientifically sound.

## Reproducible environment

The manifest records an environment fingerprint (Python version/
implementation, platform, machine, hash-seed env). This records what ran;
it does not guarantee bit-identical floats on a different environment.
The worker runs with `PYTHONHASHSEED=0` and a fixed minimal environment.
