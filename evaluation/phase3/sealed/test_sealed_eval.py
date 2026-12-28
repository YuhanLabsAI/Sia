#!/usr/bin/env python3
"""Tamper/failure scenario tests for sealed_eval (authorized test env).

Run: python3 -m unittest evaluation.phase3.sealed.test_sealed_eval
or:  python3 evaluation/phase3/sealed/test_sealed_eval.py
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sealed_eval as se  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
WORKER = os.path.join(HERE, "evaluator_worker.py")


class SealedBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = self.tmp.name
        self.bundle = os.path.join(root, "bundle")
        self.signing_key = se.generate_key(os.path.join(root, "sealer.key"))
        self.receipt_key = se.generate_key(os.path.join(root, "receipt.key"))
        self.salt = b"test-commitment-salt-0123456789"
        self.dev = [{"id": f"dev-{i}", "features": [i], "target": float(i)}
                    for i in range(5)]
        self.final = [{"id": f"fin-{i}", "features": [i],
                       "target": 10.0 + i} for i in range(4)]
        self.manifest = se.create_bundle(
            self.bundle, seal_id="test-seal", dev_records=self.dev,
            final_records=self.final, evaluator_code_path=WORKER,
            metric="mse", signing_key=self.signing_key,
            commitment_salt=self.salt, created_at=1700000000.0)
        self.preds = {r["id"]: r["target"] for r in self.final}

    def evaluate(self, **kw):
        return se.run_final_evaluation(
            self.bundle, predictions=self.preds, role="evaluator",
            signing_key=self.signing_key, evaluator_code_path=WORKER,
            worker_path=WORKER, receipt_key=self.receipt_key, **kw)

    def rewrite(self, relpath, mutate):
        path = os.path.join(self.bundle, relpath)
        with open(path, encoding="utf-8") as fh:
            obj = json.load(fh)
        mutate(obj)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(obj, fh)


class TestHappyPath(SealedBase):
    def test_verify_clean(self):
        self.assertEqual(se.verify_bundle(
            self.bundle, signing_key=self.signing_key,
            evaluator_code_path=WORKER, commitment_salt=self.salt), [])

    def test_final_evaluation_in_child_process(self):
        os.environ["SIA_SEALED_TEST_SECRET"] = "must-not-leak"
        try:
            receipt = self.evaluate()
        finally:
            del os.environ["SIA_SEALED_TEST_SECRET"]
        self.assertEqual(receipt["score"], 0.0)
        self.assertEqual(receipt["n"], 4)
        self.assertNotEqual(receipt["worker_pid"], os.getpid())
        self.assertFalse(receipt["worker_env_secret_present"])
        self.assertIn("signature", receipt)

    def test_manifest_blinds_final(self):
        text = json.dumps(self.manifest)
        for r in self.final:
            self.assertNotIn(r["id"], text)
            self.assertNotIn(repr(r["target"]), text)
        self.assertEqual(self.manifest["split"]["final_count"], 4)

    def test_final_permissions(self):
        mode = os.stat(os.path.join(
            self.bundle, "final", "final.json")).st_mode & 0o777
        self.assertEqual(mode, 0o600)
        dmode = os.stat(os.path.join(self.bundle, "final")).st_mode & 0o777
        self.assertEqual(dmode, 0o700)


class TestTampering(SealedBase):
    def test_tampered_final_dataset_detected_and_refused(self):
        self.rewrite("final/final.json",
                     lambda o: o["records"][0].update(target=999.0))
        problems = se.verify_bundle(self.bundle,
                                    signing_key=self.signing_key)
        self.assertTrue(any("final dataset" in p for p in problems))
        with self.assertRaises(se.TamperError):
            self.evaluate()

    def test_tampered_manifest_detected(self):
        self.rewrite("manifest.json",
                     lambda o: o["policy"].update(max_final_evaluations=99))
        problems = se.verify_bundle(self.bundle,
                                    signing_key=self.signing_key)
        self.assertTrue(any("manifest" in p for p in problems))

    def test_forged_signature_wrong_key_detected(self):
        other = se.generate_key(os.path.join(self.tmp.name, "other.key"))
        problems = se.verify_bundle(self.bundle, signing_key=other)
        self.assertTrue(any("signature" in p for p in problems))

    def test_tampered_evaluator_code_detected(self):
        fake = os.path.join(self.tmp.name, "fake_worker.py")
        with open(WORKER, encoding="utf-8") as fh:
            code = fh.read()
        with open(fake, "w", encoding="utf-8") as fh:
            fh.write(code + "\n# silently changed metric\n")
        problems = se.verify_bundle(self.bundle,
                                    signing_key=self.signing_key,
                                    evaluator_code_path=fake)
        self.assertTrue(any("evaluator code" in p for p in problems))

    def test_audit_edit_detected(self):
        audit = se.AuditLog(os.path.join(self.bundle, "audit.jsonl"))
        audit.append("note", "dev", {"x": 1})
        path = audit.path
        with open(path, encoding="utf-8") as fh:
            lines = fh.readlines()
        entry = json.loads(lines[-1])
        entry["details"]["x"] = 2
        lines[-1] = json.dumps(entry) + "\n"
        with open(path, "w", encoding="utf-8") as fh:
            fh.writelines(lines)
        self.assertTrue(audit.verify())

    def test_audit_delete_and_reorder_detected(self):
        audit = se.AuditLog(os.path.join(self.bundle, "audit.jsonl"))
        for i in range(3):
            audit.append("note", "dev", {"i": i})
        with open(audit.path, encoding="utf-8") as fh:
            lines = fh.readlines()
        with open(audit.path, "w", encoding="utf-8") as fh:
            fh.writelines(lines[:1] + lines[2:])  # delete middle entry
        self.assertTrue(audit.verify())

    def test_audit_truncation_detected_only_vs_signed_head(self):
        audit = se.AuditLog(os.path.join(self.bundle, "audit.jsonl"))
        audit.append("note", "dev", {"i": 1})
        head = audit.signed_head(self.signing_key)
        with open(audit.path, encoding="utf-8") as fh:
            lines = fh.readlines()
        with open(audit.path, "w", encoding="utf-8") as fh:
            fh.writelines(lines[:-1])  # truncate tail
        # Chain alone still verifies (honest limit)...
        self.assertEqual(audit.verify(), [])
        # ...but the signed head catches it.
        self.assertTrue(audit.verify_against_head(head, self.signing_key))


class TestPolicyAndLeakage(SealedBase):
    def test_dev_cannot_read_final_or_evaluate(self):
        with self.assertRaises(se.PolicyError):
            se.read_split(self.bundle, "final", role="dev")
        with self.assertRaises(se.PolicyError):
            se.run_final_evaluation(
                self.bundle, predictions=self.preds, role="dev",
                signing_key=self.signing_key, evaluator_code_path=WORKER,
                worker_path=WORKER)
        self.assertEqual(
            se.read_split(self.bundle, "dev", role="dev")["split"], "dev")

    def test_split_overlap_refused(self):
        with self.assertRaises(se.SealedError):
            se.create_bundle(
                os.path.join(self.tmp.name, "b2"), seal_id="x",
                dev_records=self.dev, final_records=[self.dev[0]],
                evaluator_code_path=WORKER, metric="mse",
                signing_key=self.signing_key, commitment_salt=self.salt)

    def test_repeated_final_evaluation_capped(self):
        self.evaluate()
        with self.assertRaises(se.PolicyError):
            self.evaluate()
        receipt = self.evaluate(override_by="auditor")
        self.assertEqual(receipt["evaluation_index"], 2)
        audit = se.AuditLog(os.path.join(self.bundle, "audit.jsonl"))
        events = [e["event"] for e in audit.entries()]
        self.assertIn("final_cap_override", events)
        self.assertEqual(audit.verify(), [])

    def test_dev_phase_final_access_blocks_evaluation(self):
        audit = se.AuditLog(os.path.join(self.bundle, "audit.jsonl"))
        audit.append("final_access", "dev", {"phase": "dev"})
        with self.assertRaises(se.PolicyError):
            self.evaluate()

    def test_leakage_scan_catches_planted_final_values(self):
        clean = {"notes.md": "dev mse was 0.5 on dev-1"}
        self.assertEqual(se.scan_for_leakage(clean, self.final), [])
        dirty = {"notes.md": f"saw target {self.final[0]['target']:.6f} "
                             f"for {self.final[0]['id']}"}
        hits = se.scan_for_leakage(dirty, self.final)
        self.assertGreaterEqual(len(hits), 2)

    def test_missing_predictions_fail_loudly(self):
        with self.assertRaises(se.SealedError):
            se.run_final_evaluation(
                self.bundle, predictions={"fin-0": 10.0}, role="evaluator",
                signing_key=self.signing_key, evaluator_code_path=WORKER,
                worker_path=WORKER)
        audit = se.AuditLog(os.path.join(self.bundle, "audit.jsonl"))
        self.assertIn("final_evaluation_failed",
                      [e["event"] for e in audit.entries()])


if __name__ == "__main__":
    unittest.main(verbosity=2)
