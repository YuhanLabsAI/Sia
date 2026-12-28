# Secure Sealed Evaluation (Phase III)

- `sealed_eval.py` — bundle creation (signed manifest, blinded final-id
  commitments, 0o700/0o600 final data), verification, role policy,
  hash-chained append-only audit log + signed head, leakage scan,
  capped final evaluation in an independent child process.
- `evaluator_worker.py` — child-process evaluator; re-verifies hashes
  itself, never receives the signing key.
- `test_sealed_eval.py` — 17 unit tests (tamper/failure scenarios).
- `run_tamper_experiments.py` — 15 end-to-end scenarios →
  `tamper_results.json` (15/15 as expected, incl. the documented
  same-OS-user non-goal).
- `THREAT_MODEL.md` — what is/is not guaranteed. Read before citing.

```bash
python3 evaluation/phase3/sealed/test_sealed_eval.py
python3 evaluation/phase3/sealed/run_tamper_experiments.py
```

Stdlib only, zero paid services, no internal LLM. HMAC signatures are
authenticity among key holders, not public-key signatures; access
control does not isolate against the same OS user. See THREAT_MODEL.md.
