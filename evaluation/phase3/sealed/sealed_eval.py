"""Secure sealed evaluation hardening (Phase III), stdlib only.

What this provides (and only this -- see THREAT_MODEL.md):
  * Tamper-EVIDENCE: SHA-256 hashes of evaluator code, dataset, manifest;
    a hash-chained append-only audit log; a signed audit head so truncation
    is detectable against the signed head.
  * Cryptographic authenticity AMONG KEY HOLDERS: HMAC-SHA256 manifest /
    receipt signatures. HMAC is symmetric: anyone holding the key can forge.
    It is not a public-key signature and proves nothing to non-key-holders.
  * Access control at the API + filesystem-permission level (final/ is
    0o700, final data 0o600, role policy checks). This does NOT isolate
    against another process running as the same OS user, who can read the
    files directly. Real isolation needs separate OS users / containers /
    a separate host, which this module does not create.
  * Process separation for final evaluation: the metric is computed in a
    child process with a scrubbed environment and resource limits. The
    child is not a sandbox: it runs as the same user and could read other
    files if its code were malicious -- which is why evaluator code is
    hash-pinned in the signed manifest and verified before execution.
  * Blinding support: dev-visible manifest contains only HMAC commitments
    of final ids (salt held by the evaluator side), never final targets.
  * Leakage detection: scan dev artifacts / logs for final ids and target
    values; audit-log check for dev-phase final access; a policy cap on
    the number of final evaluations (repeated peeking is recorded/refused).
  * Reproducible-environment fingerprint recorded in the manifest.

No confidentiality: final data is stored in plaintext (permissions only).
No internal LLM, no paid services, no network.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import platform
import subprocess
import sys
import time

try:
    import resource
except ImportError:  # non-Unix: resource limits unavailable, stated honestly
    resource = None

FORMAT = "sia-sealed-phase3/1"


class SealedError(Exception):
    pass


class PolicyError(SealedError):
    pass


class TamperError(SealedError):
    pass


# ---------------------------------------------------------------- primitives
def canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, default=str).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def hash_obj(obj) -> str:
    return sha256_hex(canonical(obj))


def hash_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def hmac_hex(key: bytes, data: bytes) -> str:
    return hmac.new(key, data, hashlib.sha256).hexdigest()


def verify_hmac(key: bytes, data: bytes, expected: str) -> bool:
    return hmac.compare_digest(hmac_hex(key, data), expected or "")


def generate_key(path) -> bytes:
    """Create a 32-byte key file with 0o600 perms; refuse to overwrite."""
    if os.path.exists(path):
        raise SealedError(f"key file already exists, not overwriting: {path}")
    key = os.urandom(32)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as fh:
        fh.write(key)
    return key


def load_key(path) -> bytes:
    with open(path, "rb") as fh:
        key = fh.read()
    if len(key) < 16:
        raise SealedError("key too short (<16 bytes)")
    return key


def env_fingerprint() -> dict:
    return {
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "hash_seed_env": os.environ.get("PYTHONHASHSEED"),
        "note": "Fingerprint records the environment; it does not make a "
                "different environment reproduce bit-identical floats.",
    }


# ---------------------------------------------------------------- audit log
class AuditLog:
    """Append-only JSONL log with a SHA-256 hash chain.

    Editing, deleting or reordering an entry breaks the chain. Truncating
    the tail is detectable only against a previously signed head
    (``signed_head`` / ``verify_against_head``) held outside the bundle.
    Appending is the only operation offered; there is no edit/delete API.
    """

    def __init__(self, path):
        self.path = path

    def entries(self):
        if not os.path.exists(self.path):
            return []
        out = []
        with open(self.path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
        return out

    def append(self, event, actor, details=None, timestamp=None):
        entries = self.entries()
        prev = entries[-1]["entry_hash"] if entries else "GENESIS"
        entry = {
            "seq": len(entries),
            "timestamp": time.time() if timestamp is None else timestamp,
            "event": event,
            "actor": actor,
            "details": details or {},
            "prev_hash": prev,
        }
        entry["entry_hash"] = hash_obj(entry)
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, sort_keys=True) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        return entry

    def verify(self):
        """Return list of problems ([] = chain intact)."""
        problems = []
        prev = "GENESIS"
        for i, entry in enumerate(self.entries()):
            if entry.get("seq") != i:
                problems.append(f"entry {i}: seq={entry.get('seq')} "
                                "(deleted or reordered entry)")
            if entry.get("prev_hash") != prev:
                problems.append(f"entry {i}: prev_hash mismatch "
                                "(deleted/reordered/edited predecessor)")
            body = {k: v for k, v in entry.items() if k != "entry_hash"}
            if hash_obj(body) != entry.get("entry_hash"):
                problems.append(f"entry {i}: entry_hash mismatch (edited)")
            prev = entry.get("entry_hash")
        return problems

    def signed_head(self, key: bytes, key_id="audit") -> dict:
        entries = self.entries()
        head = {"count": len(entries),
                "head_hash": entries[-1]["entry_hash"] if entries else "GENESIS"}
        head["signature"] = {"alg": "HMAC-SHA256", "key_id": key_id,
                             "value": hmac_hex(key, canonical(head))}
        return head

    def verify_against_head(self, head: dict, key: bytes):
        problems = self.verify()
        body = {k: v for k, v in head.items() if k != "signature"}
        sig = (head.get("signature") or {}).get("value", "")
        if not verify_hmac(key, canonical(body), sig):
            problems.append("signed head signature invalid")
            return problems
        entries = self.entries()
        if len(entries) < body["count"]:
            problems.append(
                f"audit log truncated: {len(entries)} entries < signed "
                f"head count {body['count']}")
        elif body["count"] and entries[body["count"] - 1]["entry_hash"] \
                != body["head_hash"]:
            problems.append("audit head hash mismatch vs signed head")
        return problems


# ------------------------------------------------------------------- policy
# action -> roles allowed. Final data: evaluator/auditor only, and only the
# evaluator may run a final evaluation. Dev never touches final.
POLICY = {
    ("read", "dev"): {"dev", "evaluator", "auditor"},
    ("read", "final"): {"evaluator", "auditor"},
    ("evaluate", "final"): {"evaluator"},
    ("evaluate", "dev"): {"dev", "evaluator"},
    ("audit", "log"): {"auditor", "evaluator"},
    ("override", "final_cap"): {"auditor"},
}


def require(role, action, target):
    allowed = POLICY.get((action, target), set())
    if role not in allowed:
        raise PolicyError(
            f"role '{role}' may not {action} '{target}' "
            f"(allowed: {sorted(allowed) or 'none'})")


# ------------------------------------------------------------------- bundle
def _write_json(path, obj, mode=0o644):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, sort_keys=True, indent=2)
        fh.write("\n")
    os.chmod(path, mode)


def create_bundle(bundle_dir, *, seal_id, dev_records, final_records,
                  evaluator_code_path, metric, signing_key,
                  commitment_salt, key_id="sealer",
                  max_final_evaluations=1, created_at=None, actor="sealer"):
    """Create a sealed bundle. dev/final records: [{id, features, target}].

    Layout: manifest.json (dev-visible, signed), dev/dev.json,
    final/final.json (0o700 dir / 0o600 file), audit.jsonl.
    The signing key and commitment salt are NOT written into the bundle.
    """
    dev_ids = [r["id"] for r in dev_records]
    final_ids = [r["id"] for r in final_records]
    overlap = sorted(set(dev_ids) & set(final_ids), key=str)
    if overlap:
        raise SealedError(f"dev/final split overlap: {overlap}")
    if len(set(dev_ids)) != len(dev_ids) or \
            len(set(final_ids)) != len(final_ids):
        raise SealedError("duplicate ids within a split")
    if os.path.exists(os.path.join(bundle_dir, "manifest.json")):
        raise SealedError("bundle already sealed; refusing to overwrite")
    os.makedirs(os.path.join(bundle_dir, "dev"), exist_ok=True)
    final_dir = os.path.join(bundle_dir, "final")
    os.makedirs(final_dir, exist_ok=True)
    os.chmod(final_dir, 0o700)

    dev_obj = {"split": "dev", "records": dev_records}
    final_obj = {"split": "final", "records": final_records}
    _write_json(os.path.join(bundle_dir, "dev", "dev.json"), dev_obj)
    _write_json(os.path.join(final_dir, "final.json"), final_obj, mode=0o600)

    manifest = {
        "format": FORMAT,
        "seal_id": seal_id,
        "created_at": time.time() if created_at is None else created_at,
        "evaluator": {
            "metric": metric,
            "code_path_name": os.path.basename(evaluator_code_path),
            "code_sha256": hash_file(evaluator_code_path),
        },
        "dev_dataset_sha256": hash_obj(dev_obj),
        "final_dataset_sha256": hash_obj(final_obj),
        "split": {
            "dev_ids": dev_ids,
            "dev_count": len(dev_ids),
            "final_count": len(final_ids),
            # Blinding: commitments only; salt stays evaluator-side.
            "final_id_commitments": [
                hmac_hex(commitment_salt, canonical(i)) for i in final_ids],
        },
        "policy": {"max_final_evaluations": max_final_evaluations},
        "environment": env_fingerprint(),
    }
    manifest["manifest_sha256"] = hash_obj(manifest)
    manifest["signature"] = {
        "alg": "HMAC-SHA256", "key_id": key_id,
        "value": hmac_hex(signing_key, canonical(
            {k: v for k, v in manifest.items() if k != "signature"})),
        "note": "Symmetric HMAC: authenticity among key holders only.",
    }
    _write_json(os.path.join(bundle_dir, "manifest.json"), manifest)
    audit = AuditLog(os.path.join(bundle_dir, "audit.jsonl"))
    audit.append("sealed", actor,
                 {"seal_id": seal_id,
                  "manifest_sha256": manifest["manifest_sha256"],
                  "dev_count": len(dev_ids),
                  "final_count": len(final_ids)},
                 timestamp=created_at)
    return manifest


def load_manifest(bundle_dir):
    with open(os.path.join(bundle_dir, "manifest.json"),
              encoding="utf-8") as fh:
        return json.load(fh)


def verify_bundle(bundle_dir, *, signing_key=None, evaluator_code_path=None,
                  commitment_salt=None):
    """Return list of problems ([] = intact as far as checks reach)."""
    problems = []
    try:
        manifest = load_manifest(bundle_dir)
    except (OSError, ValueError) as exc:
        return [f"manifest unreadable: {exc}"]
    body = {k: v for k, v in manifest.items()
            if k not in ("signature", "manifest_sha256")}
    if hash_obj(body) != manifest.get("manifest_sha256"):
        problems.append("manifest_sha256 mismatch (manifest edited)")
    if signing_key is not None:
        sig = (manifest.get("signature") or {}).get("value", "")
        signed_body = {k: v for k, v in manifest.items() if k != "signature"}
        if not verify_hmac(signing_key, canonical(signed_body), sig):
            problems.append("manifest HMAC signature invalid "
                            "(edited manifest or wrong key)")
    for split, key in (("dev", "dev_dataset_sha256"),
                       ("final", "final_dataset_sha256")):
        path = os.path.join(bundle_dir, split, f"{split}.json")
        try:
            with open(path, encoding="utf-8") as fh:
                obj = json.load(fh)
        except (OSError, ValueError) as exc:
            problems.append(f"{split} dataset unreadable: {exc}")
            continue
        if hash_obj(obj) != manifest.get(key):
            problems.append(f"{split} dataset hash mismatch (tampered)")
        if split == "final" and commitment_salt is not None:
            commitments = [hmac_hex(commitment_salt, canonical(r["id"]))
                           for r in obj["records"]]
            if commitments != manifest["split"]["final_id_commitments"]:
                problems.append("final id commitments mismatch "
                                "(final ids changed or wrong salt)")
    if evaluator_code_path is not None:
        if hash_file(evaluator_code_path) != \
                manifest["evaluator"]["code_sha256"]:
            problems.append("evaluator code hash mismatch "
                            "(evaluator changed after sealing)")
    audit = AuditLog(os.path.join(bundle_dir, "audit.jsonl"))
    problems += [f"audit: {p}" for p in audit.verify()]
    return problems


def read_split(bundle_dir, split, role):
    """Role-gated read. NOTE: same-OS-user processes can bypass this by
    reading the file directly; see THREAT_MODEL.md."""
    require(role, "read", split)
    path = os.path.join(bundle_dir, split, f"{split}.json")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def scan_for_leakage(texts, final_records):
    """Flag final ids / target values appearing in dev-side texts.

    Exact string match on id and on target repr / 6-decimal rounding.
    This catches verbatim leakage, not encoded/derived leakage.
    """
    needles = {}
    for r in final_records:
        needles[str(r["id"])] = f"final id {r['id']!r}"
        t = r.get("target")
        if isinstance(t, (int, float)):
            needles[repr(t)] = f"final target {t!r} (id {r['id']!r})"
            needles[f"{t:.6f}"] = f"final target {t:.6f} (id {r['id']!r})"
    hits = []
    for name, text in texts.items():
        for needle, what in needles.items():
            if needle and needle in text:
                hits.append({"artifact": name, "leaked": what,
                             "matched": needle})
    return hits


def audit_access_violations(bundle_dir):
    audit = AuditLog(os.path.join(bundle_dir, "audit.jsonl"))
    return [e for e in audit.entries()
            if e["event"] == "final_access" and
            e["details"].get("phase") == "dev"]


# ------------------------------------------------- independent evaluator run
def _limit_resources(cpu_seconds=30, mem_bytes=1 << 30):
    def _apply():
        if resource is not None:
            resource.setrlimit(resource.RLIMIT_CPU,
                               (cpu_seconds, cpu_seconds + 5))
            try:
                resource.setrlimit(resource.RLIMIT_AS,
                                   (mem_bytes, mem_bytes))
            except (ValueError, OSError):
                pass
    return _apply


def run_final_evaluation(bundle_dir, *, predictions, role, signing_key,
                         evaluator_code_path, worker_path,
                         receipt_key=None, override_by=None,
                         timeout=60, actor="evaluator"):
    """Verify, then compute the metric in a scrubbed child process.

    predictions: {id: value} or list aligned with final record order.
    Refuses on: wrong role, tampered bundle, dev-phase final access in the
    audit log, or exceeding max_final_evaluations without an auditor
    override (which is itself audit-logged).
    """
    require(role, "evaluate", "final")
    problems = verify_bundle(bundle_dir, signing_key=signing_key,
                             evaluator_code_path=evaluator_code_path)
    if problems:
        raise TamperError("final evaluation refused: " + "; ".join(problems))
    violations = audit_access_violations(bundle_dir)
    if violations:
        raise PolicyError(
            f"final evaluation refused: {len(violations)} dev-phase final "
            "access(es) in audit log; holdout compromised")
    manifest = load_manifest(bundle_dir)
    audit = AuditLog(os.path.join(bundle_dir, "audit.jsonl"))
    done = sum(1 for e in audit.entries() if e["event"] == "final_evaluation")
    cap = manifest["policy"]["max_final_evaluations"]
    if done >= cap:
        if override_by is None:
            raise PolicyError(
                f"final evaluation cap reached ({done}/{cap}); repeated "
                "final evaluation needs an auditor override")
        require(override_by, "override", "final_cap")
        audit.append("final_cap_override", override_by,
                     {"prior_final_evaluations": done, "cap": cap})

    job = {
        "manifest_path": os.path.abspath(
            os.path.join(bundle_dir, "manifest.json")),
        "final_path": os.path.abspath(
            os.path.join(bundle_dir, "final", "final.json")),
        "evaluator_code_path": os.path.abspath(evaluator_code_path),
        "predictions": predictions,
    }
    # Scrubbed environment: no signing key, no inherited secrets.
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
           "PYTHONHASHSEED": "0", "SIA_SEALED_WORKER": "1"}
    proc = subprocess.run(
        [sys.executable, os.path.abspath(worker_path)],
        input=json.dumps(job), capture_output=True, text=True,
        timeout=timeout, env=env, cwd=bundle_dir,
        preexec_fn=_limit_resources() if os.name == "posix" else None)
    if proc.returncode != 0:
        audit.append("final_evaluation_failed", actor,
                     {"returncode": proc.returncode,
                      "stderr_tail": proc.stderr[-500:]})
        raise SealedError(f"evaluator worker failed rc={proc.returncode}: "
                          f"{proc.stderr[-500:]}")
    result = json.loads(proc.stdout.strip().splitlines()[-1])
    if result.get("manifest_sha256") != manifest["manifest_sha256"]:
        raise TamperError("worker result manifest hash mismatch")
    receipt = {
        "seal_id": manifest["seal_id"],
        "metric": manifest["evaluator"]["metric"],
        "score": result["score"],
        "n": result["n"],
        "manifest_sha256": manifest["manifest_sha256"],
        "final_dataset_sha256": manifest["final_dataset_sha256"],
        "evaluator_code_sha256": manifest["evaluator"]["code_sha256"],
        "worker_pid": result.get("worker_pid"),
        "worker_env_secret_present": result.get("env_secret_present"),
        "evaluation_index": done + 1,
        "evaluated_at": time.time(),
    }
    if receipt_key is not None:
        receipt["signature"] = {
            "alg": "HMAC-SHA256", "key_id": "receipt",
            "value": hmac_hex(receipt_key, canonical(receipt))}
    audit.append("final_evaluation", actor,
                 {"score": receipt["score"], "n": receipt["n"],
                  "evaluation_index": done + 1,
                  "worker_pid": receipt["worker_pid"]})
    return receipt
