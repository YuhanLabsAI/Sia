#!/usr/bin/env python3
"""Independent evaluator worker: runs as a separate process.

Reads one JSON job on stdin, re-verifies manifest/dataset/evaluator-code
hashes itself (does not trust the parent), computes the sealed metric,
prints one JSON result line. It never receives the signing key, so it
cannot forge a manifest; it reports whether a marker secret leaked into
its environment (it should not).
"""
import hashlib
import json
import os
import sys


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, default=str).encode("utf-8")


def hash_obj(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def hash_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def metric_score(metric, preds, targets):
    n = len(targets)
    if metric == "mse":
        return sum((p - t) ** 2 for p, t in zip(preds, targets)) / n
    if metric == "mae":
        return sum(abs(p - t) for p, t in zip(preds, targets)) / n
    if metric == "accuracy":
        return sum(1 for p, t in zip(preds, targets) if p == t) / n
    raise ValueError(f"unknown metric {metric!r}")


def main():
    job = json.load(sys.stdin)
    with open(job["manifest_path"], encoding="utf-8") as fh:
        manifest = json.load(fh)
    body = {k: v for k, v in manifest.items()
            if k not in ("signature", "manifest_sha256")}
    if hash_obj(body) != manifest["manifest_sha256"]:
        raise SystemExit("worker: manifest hash mismatch")
    with open(job["final_path"], encoding="utf-8") as fh:
        final = json.load(fh)
    if hash_obj(final) != manifest["final_dataset_sha256"]:
        raise SystemExit("worker: final dataset hash mismatch")
    if hash_file(job["evaluator_code_path"]) != \
            manifest["evaluator"]["code_sha256"]:
        raise SystemExit("worker: evaluator code hash mismatch")
    records = final["records"]
    targets = [r["target"] for r in records]
    raw = job["predictions"]
    if isinstance(raw, dict):
        missing = [r["id"] for r in records if str(r["id"]) not in raw
                   and r["id"] not in raw]
        if missing:
            raise SystemExit(f"worker: missing predictions for {missing}")
        preds = [raw.get(r["id"], raw.get(str(r["id"]))) for r in records]
    else:
        preds = list(raw)
    if len(preds) != len(targets):
        raise SystemExit("worker: prediction/target length mismatch")
    print(json.dumps({
        "score": metric_score(manifest["evaluator"]["metric"],
                              preds, targets),
        "n": len(targets),
        "manifest_sha256": manifest["manifest_sha256"],
        "worker_pid": os.getpid(),
        "env_secret_present": "SIA_SEALED_TEST_SECRET" in os.environ,
    }))


if __name__ == "__main__":
    main()
