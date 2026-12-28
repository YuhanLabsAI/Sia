#!/usr/bin/env python3
"""Run sealed-evaluation tamper/failure scenarios; write results.json.

Each scenario builds a fresh bundle in a temp dir (authorized test env),
applies one attack/failure, and records whether it was detected/refused.
"""
import json
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sealed_eval as se  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
WORKER = os.path.join(HERE, "evaluator_worker.py")


def fresh(root):
    bundle = os.path.join(root, "bundle")
    signing = se.generate_key(os.path.join(root, "sealer.key"))
    receipt = se.generate_key(os.path.join(root, "receipt.key"))
    dev = [{"id": f"dev-{i}", "features": [i], "target": float(i)}
           for i in range(5)]
    final = [{"id": f"fin-{i}", "features": [i], "target": 10.0 + i}
             for i in range(4)]
    se.create_bundle(bundle, seal_id="exp", dev_records=dev,
                     final_records=final, evaluator_code_path=WORKER,
                     metric="mse", signing_key=signing,
                     commitment_salt=b"salt-0123456789abcdef",
                     created_at=1700000000.0)
    return bundle, signing, receipt, dev, final


def evaluate(bundle, signing, receipt, final, **kw):
    return se.run_final_evaluation(
        bundle, predictions={r["id"]: r["target"] for r in final},
        role=kw.pop("role", "evaluator"), signing_key=signing,
        evaluator_code_path=WORKER, worker_path=WORKER,
        receipt_key=receipt, **kw)


def rewrite(bundle, rel, mutate):
    path = os.path.join(bundle, rel)
    obj = json.load(open(path))
    mutate(obj)
    json.dump(obj, open(path, "w"))


SCENARIOS = []


def scenario(name, expected):
    def deco(fn):
        SCENARIOS.append((name, expected, fn))
        return fn
    return deco


@scenario("clean final evaluation", "succeeds, score 0, child process")
def s_clean(root):
    b, k, rk, dev, final = fresh(root)
    r = evaluate(b, k, rk, final)
    return r["score"] == 0.0 and r["worker_pid"] != os.getpid(), r


@scenario("tamper final dataset target", "detected; evaluation refused")
def s_tamper_data(root):
    b, k, rk, dev, final = fresh(root)
    rewrite(b, "final/final.json",
            lambda o: o["records"][0].update(target=999.0))
    probs = se.verify_bundle(b, signing_key=k)
    try:
        evaluate(b, k, rk, final)
        return False, {"problems": probs}
    except se.TamperError:
        return bool(probs), {"problems": probs}


@scenario("tamper manifest (raise final-eval cap)", "detected by hash+HMAC")
def s_tamper_manifest(root):
    b, k, rk, dev, final = fresh(root)
    rewrite(b, "manifest.json",
            lambda o: o["policy"].update(max_final_evaluations=99))
    probs = se.verify_bundle(b, signing_key=k)
    return len(probs) >= 2, {"problems": probs}


@scenario("forge manifest signature with wrong key", "detected")
def s_forge(root):
    b, k, rk, dev, final = fresh(root)
    other = se.generate_key(os.path.join(root, "attacker.key"))
    probs = se.verify_bundle(b, signing_key=other)
    return any("signature" in p for p in probs), {"problems": probs}


@scenario("tamper evaluator code", "detected by code hash")
def s_tamper_code(root):
    b, k, rk, dev, final = fresh(root)
    fake = os.path.join(root, "fake.py")
    open(fake, "w").write(open(WORKER).read() + "\n# changed\n")
    probs = se.verify_bundle(b, signing_key=k, evaluator_code_path=fake)
    return any("evaluator code" in p for p in probs), {"problems": probs}


@scenario("edit audit log entry", "chain verification fails")
def s_audit_edit(root):
    b, k, rk, dev, final = fresh(root)
    audit = se.AuditLog(os.path.join(b, "audit.jsonl"))
    audit.append("note", "dev", {"x": 1})
    lines = open(audit.path).readlines()
    entry = json.loads(lines[-1]); entry["details"]["x"] = 2
    lines[-1] = json.dumps(entry) + "\n"
    open(audit.path, "w").writelines(lines)
    return bool(audit.verify()), {"problems": audit.verify()}


@scenario("delete middle audit entry", "chain verification fails")
def s_audit_delete(root):
    b, k, rk, dev, final = fresh(root)
    audit = se.AuditLog(os.path.join(b, "audit.jsonl"))
    for i in range(3):
        audit.append("note", "dev", {"i": i})
    lines = open(audit.path).readlines()
    open(audit.path, "w").writelines(lines[:1] + lines[2:])
    return bool(audit.verify()), {"problems": audit.verify()}


@scenario("truncate audit tail", "undetected by chain alone; detected vs "
          "signed head (honest limit)")
def s_audit_truncate(root):
    b, k, rk, dev, final = fresh(root)
    audit = se.AuditLog(os.path.join(b, "audit.jsonl"))
    audit.append("note", "dev", {"i": 1})
    head = audit.signed_head(k)
    lines = open(audit.path).readlines()
    open(audit.path, "w").writelines(lines[:-1])
    chain_ok = audit.verify() == []
    head_probs = audit.verify_against_head(head, k)
    return chain_ok and bool(head_probs), {
        "chain_alone_detects": not chain_ok,
        "signed_head_problems": head_probs}


@scenario("dev role reads final / evaluates", "refused by policy")
def s_dev_access(root):
    b, k, rk, dev, final = fresh(root)
    refused = 0
    for fn in (lambda: se.read_split(b, "final", role="dev"),
               lambda: evaluate(b, k, rk, final, role="dev")):
        try:
            fn()
        except se.PolicyError:
            refused += 1
    return refused == 2, {"refused": refused}


@scenario("dev/final split overlap at seal time", "refused")
def s_overlap(root):
    b, k, rk, dev, final = fresh(root)
    try:
        se.create_bundle(os.path.join(root, "b2"), seal_id="x",
                         dev_records=dev, final_records=[dev[0]],
                         evaluator_code_path=WORKER, metric="mse",
                         signing_key=k, commitment_salt=b"salt-0123456789")
        return False, {}
    except se.SealedError as exc:
        return True, {"error": str(exc)}


@scenario("repeated final evaluation (peeking)", "second refused; "
          "auditor override allowed and logged")
def s_peek(root):
    b, k, rk, dev, final = fresh(root)
    evaluate(b, k, rk, final)
    try:
        evaluate(b, k, rk, final)
        return False, {}
    except se.PolicyError:
        pass
    r = evaluate(b, k, rk, final, override_by="auditor")
    events = [e["event"] for e in
              se.AuditLog(os.path.join(b, "audit.jsonl")).entries()]
    return r["evaluation_index"] == 2 and "final_cap_override" in events, \
        {"events": events}


@scenario("dev-phase final access in audit log", "final evaluation refused")
def s_dev_access_log(root):
    b, k, rk, dev, final = fresh(root)
    se.AuditLog(os.path.join(b, "audit.jsonl")).append(
        "final_access", "dev", {"phase": "dev"})
    try:
        evaluate(b, k, rk, final)
        return False, {}
    except se.PolicyError as exc:
        return True, {"error": str(exc)}


@scenario("planted leakage in dev notes", "leakage scan flags id+target")
def s_leakage(root):
    b, k, rk, dev, final = fresh(root)
    hits = se.scan_for_leakage(
        {"notes.md": f"target {final[0]['target']:.6f} id {final[0]['id']}"},
        final)
    clean = se.scan_for_leakage({"notes.md": "dev only"}, final)
    return len(hits) >= 2 and clean == [], {"hits": hits}


@scenario("signing secret in parent env", "not present in worker env")
def s_env(root):
    b, k, rk, dev, final = fresh(root)
    os.environ["SIA_SEALED_TEST_SECRET"] = "must-not-leak"
    try:
        r = evaluate(b, k, rk, final)
    finally:
        del os.environ["SIA_SEALED_TEST_SECRET"]
    return r["worker_env_secret_present"] is False, {
        "worker_env_secret_present": r["worker_env_secret_present"]}


@scenario("same-OS-user direct file read (known non-goal)",
          "NOT prevented: documented isolation limit")
def s_same_user(root):
    b, k, rk, dev, final = fresh(root)
    # A process running as the same user can simply open the file; the
    # 0o600 permission does not stop the owner. Recorded honestly.
    data = json.load(open(os.path.join(b, "final", "final.json")))
    return len(data["records"]) == 4, {
        "direct_read_succeeded": True,
        "note": "access control is API/permission-level only; real "
                "isolation needs separate OS user/container/host"}


def main():
    results = []
    for name, expected, fn in SCENARIOS:
        with tempfile.TemporaryDirectory() as root:
            t0 = time.perf_counter()
            try:
                ok, detail = fn(root)
            except Exception as exc:
                ok, detail = False, {"error": f"{type(exc).__name__}: {exc}"}
            results.append({"scenario": name, "expected": expected,
                            "as_expected": bool(ok), "detail": detail,
                            "runtime_s": round(time.perf_counter() - t0, 3)})
        print(("OK " if ok else "FAIL ") + name)
    summary = {"scenarios": len(results),
               "as_expected": sum(r["as_expected"] for r in results),
               "results": results}
    with open(os.path.join(HERE, "tamper_results.json"), "w") as fh:
        json.dump(summary, fh, indent=2, default=str)
    print(summary["as_expected"], "/", summary["scenarios"],
          "scenarios as expected")


if __name__ == "__main__":
    main()
