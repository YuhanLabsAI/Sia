"""Portable research workspaces: create/open/export/import with integrity
hashes, W3C-PROV-style provenance, RO-Crate metadata, and long-horizon
checkpoint / restore / branch support.

Checkpoint: immutable hash-manifest snapshot under checkpoints/<id>/;
restore verifies every hash before touching live state and keeps
provenance append-only; branch forks an independent workspace with a
new id and recorded lineage. Saves are atomic + fsynced and guarded
by an advisory file lock (cooperating processes, not access control).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import time
import uuid
import zipfile
from contextlib import contextmanager

from .errors import ValidationError, NotFoundError
from .research import KnowledgeStore


_CHECKPOINT_FORMAT = "sia-workspace-checkpoint/1.0"
_MAX_IMPORT_BYTES = 512 * 1024 * 1024
_MAX_IMPORT_MEMBERS = 10_000
_BRANCH_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


def _sha(data: bytes):
    return hashlib.sha256(data).hexdigest()


def _canonical_hash(obj):
    return _sha(json.dumps(obj, sort_keys=True, default=str).encode())


def _fsync_dir(path):
    try:
        fd = os.open(path, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    except OSError:
        pass


def _atomic_write(path, data: bytes):
    tmp = path + ".tmp-" + uuid.uuid4().hex[:8]
    with open(tmp, "wb") as fh:
        fh.write(data); fh.flush(); os.fsync(fh.fileno())
    os.replace(tmp, path)
    _fsync_dir(os.path.dirname(os.path.abspath(path)))


def _plain_name(name):
    return isinstance(name, str) and name not in ("", ".", "..") \
        and "/" not in name and "\\" not in name \
        and not name.startswith(".") and not os.path.isabs(name) \
        and "\x00" not in name


class Workspace:
    def __init__(self, path, name=None):
        self.path = os.path.abspath(path)
        self.name = name or os.path.basename(self.path)
        self.id = uuid.uuid4().hex
        self.created_at = time.time()
        self.objectives = []
        self.questions = []
        self.decisions = []
        self.limitations = []
        self.artifacts = {}       # name -> {sha256, bytes}
        self.provenance = []      # PROV-style records
        self.knowledge = KnowledgeStore()
        self.branch_name = "main"
        self.parent_workspace_id = None
        self.branched_from_checkpoint = None
        self.branches = []
        self.head_checkpoint = None

    @contextmanager
    def _locked(self):
        os.makedirs(self.path, exist_ok=True)
        fh = open(os.path.join(self.path, ".sia-lock"), "a+")
        try:
            try:
                import fcntl
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
            except Exception:
                pass
            yield
        finally:
            fh.close()

    # ----- lifecycle -----
    @classmethod
    def create(cls, path, name=None, objective=None):
        if os.path.exists(os.path.join(path, "sia-workspace.json")):
            raise ValidationError(f"workspace already exists at {path}")
        os.makedirs(os.path.join(path, "artifacts"), exist_ok=True)
        ws = cls(path, name)
        if objective:
            ws.objectives.append(objective)
        ws.record_provenance("workspace.create", {"name": ws.name})
        ws.save()
        return ws

    @classmethod
    def open(cls, path):
        meta_file = os.path.join(path, "sia-workspace.json")
        if not os.path.exists(meta_file):
            raise NotFoundError(f"no Sia workspace at {path}")
        with open(meta_file) as fh:
            meta = json.load(fh)
        if not isinstance(meta, dict) or "id" not in meta:
            raise ValidationError("workspace metadata is malformed")
        ws = cls(path, meta.get("name"))
        ws.id = meta["id"]; ws.created_at = meta.get("created_at", time.time())
        for field in ("objectives", "questions", "decisions", "limitations",
                      "provenance", "branches"):
            value = meta.get(field, [])
            if not isinstance(value, list):
                raise ValidationError(f"workspace field {field} is malformed")
            setattr(ws, field, value)
        artifacts = meta.get("artifacts", {})
        if not isinstance(artifacts, dict):
            raise ValidationError("workspace artifacts index is malformed")
        for art_name, info in artifacts.items():
            # Tampered index must not turn verify/export into an
            # arbitrary-file read outside artifacts/.
            if not _plain_name(art_name) or not isinstance(info, dict) \
                    or not isinstance(info.get("sha256"), str):
                raise ValidationError(
                    f"workspace artifact index entry malformed: {art_name!r}")
        ws.artifacts = artifacts
        ws.branch_name = meta.get("branch", "main")
        ws.parent_workspace_id = meta.get("parent_workspace_id")
        ws.branched_from_checkpoint = meta.get("branched_from_checkpoint")
        ws.head_checkpoint = meta.get("head_checkpoint")
        ws.knowledge = KnowledgeStore.from_dict(meta.get("knowledge", {}))
        return ws

    def save(self):
        os.makedirs(os.path.join(self.path, "artifacts"), exist_ok=True)
        meta = self.to_dict()
        with self._locked():
            for name, payload in (("sia-workspace.json", meta),
                                  ("ro-crate-metadata.json", self.ro_crate())):
                _atomic_write(os.path.join(self.path, name),
                              json.dumps(payload, indent=2,
                                         default=str).encode())
        return meta

    def to_dict(self):
        return {"id": self.id, "name": self.name, "path": self.path,
                "created_at": self.created_at,
                "objectives": self.objectives, "questions": self.questions,
                "decisions": self.decisions, "limitations": self.limitations,
                "artifacts": self.artifacts, "provenance": self.provenance,
                "knowledge": self.knowledge.to_dict(),
                "branch": self.branch_name,
                "parent_workspace_id": self.parent_workspace_id,
                "branched_from_checkpoint": self.branched_from_checkpoint,
                "branches": self.branches,
                "head_checkpoint": self.head_checkpoint,
                "format": "sia-workspace/1.0"}

    # ----- content -----
    def add_artifact(self, name, content):
        if not _plain_name(name):
            raise ValidationError("artifact name must be a plain filename")
        data = content.encode() if isinstance(content, str) else bytes(content)
        dest = os.path.join(self.path, "artifacts", name)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        if os.path.islink(dest):
            raise ValidationError(
                "artifact target is a symlink; refusing to write through it")
        _atomic_write(dest, data)
        self.artifacts[name] = {"sha256": _sha(data), "bytes": len(data),
                                "added_at": time.time()}
        self.record_provenance("artifact.add",
                               {"name": name, "sha256": _sha(data)})
        self.save()
        return self.artifacts[name]

    def verify_artifacts(self):
        report = {}
        for name, info in self.artifacts.items():
            dest = os.path.join(self.path, "artifacts", name)
            if os.path.islink(dest) or not os.path.exists(dest):
                report[name] = {"ok": False, "reason":
                                "symlink" if os.path.islink(dest) else "missing"}
                continue
            with open(dest, "rb") as fh:
                digest = _sha(fh.read())
            report[name] = {"ok": digest == info["sha256"],
                            "sha256": digest, "expected": info["sha256"]}
        return {"artifacts": report,
                "all_ok": all(v["ok"] for v in report.values())}

    def record_provenance(self, activity, details=None, agent="host-agent"):
        rec = {"id": uuid.uuid4().hex, "activity": activity,
               "agent": agent, "details": details or {},
               "timestamp": time.time()}
        self.provenance.append(rec)
        return rec

    def _export_params(self):
        """Claim-evidence graph + artifacts + activities for the
        PROV/RO-Crate exporters in provenance.py."""
        knowledge = self.knowledge.to_dict()
        source_ids = set()
        for claim in knowledge["claims"].values():
            source_ids.update(claim.get("source_ids") or [])
        for ev in knowledge["evidence"].values():
            if ev.get("source_id"):
                source_ids.add(ev["source_id"])
        # source nodes may carry full records in the knowledge graph
        sources = []
        for sid in sorted(source_ids, key=str):
            node = knowledge["nodes"].get(sid, {})
            sources.append({"id": sid, "doi": node.get("doi"),
                            "title": node.get("label"),
                            "is_retracted": node.get("is_retracted"),
                            "retraction_status":
                                node.get("retraction_status")})
        activities = []
        for rec in self.provenance:
            act = {"id": rec["id"], "type": rec["activity"],
                   "started_at": time.strftime(
                       "%Y-%m-%dT%H:%M:%SZ",
                       time.gmtime(rec["timestamp"]))}
            name = (rec.get("details") or {}).get("name")
            if rec["activity"] == "artifact.add" and name:
                act["generated"] = [name]
            activities.append(act)
        return {"claims": list(knowledge["claims"].values()),
                "evidence": list(knowledge["evidence"].values()),
                "sources": sources,
                "artifacts": [{"name": n, "sha256": i["sha256"],
                               "bytes": i["bytes"]}
                              for n, i in self.artifacts.items()],
                "activities": activities, "name": self.name,
                "description": "; ".join(self.objectives)
                or "Sia research workspace"}

    def prov_json(self):
        """W3C PROV-JSON export: artifacts, activities, agents and the
        claim-evidence-source graph (see provenance.export_prov).
        Workspaces without claims still export artifacts/activities."""
        from .provenance import export_prov
        params = self._export_params()
        if not params["claims"]:
            params["claims"] = [{"id": "_workspace",
                                 "text": self.name,
                                 "classification": "unverified_claim"}]
            doc = export_prov(params)["document"]
            doc["entity"].pop("sia:claim/_workspace", None)
            return doc
        return export_prov(params)["document"]

    def ro_crate(self):
        """RO-Crate 1.1 export (see provenance.export_ro_crate)."""
        from .provenance import export_ro_crate
        params = self._export_params()
        if not params["claims"]:
            params["claims"] = [{"id": "_workspace",
                                 "text": self.name,
                                 "classification": "unverified_claim"}]
            doc = export_ro_crate(params)["document"]
            doc["@graph"] = [e for e in doc["@graph"]
                             if e.get("@id") != "#claim-_workspace"]
            return doc
        return export_ro_crate(params)["document"]

    # ----- long-horizon: checkpoint / restore / branch -----
    def _checkpoints_dir(self):
        return os.path.join(self.path, "checkpoints")

    def _state_snapshot(self):
        return {"objectives": self.objectives, "questions": self.questions,
                "decisions": self.decisions, "limitations": self.limitations,
                "artifacts": self.artifacts,
                "knowledge": self.knowledge.to_dict(),
                "branch": self.branch_name}

    def checkpoint(self, label=None):
        """Immutable, hash-verified snapshot of state + artifacts."""
        check = self.verify_artifacts()
        if not check["all_ok"]:
            raise ValidationError(
                f"refusing to checkpoint corrupt artifacts: {check}")
        cid = uuid.uuid4().hex[:16]
        state = self._state_snapshot()
        manifest = {
            "format": _CHECKPOINT_FORMAT, "checkpoint_id": cid,
            "label": label, "workspace_id": self.id,
            "branch": self.branch_name,
            "parent_checkpoint": self.head_checkpoint,
            "created_at": time.time(), "state": state,
            "state_sha256": _canonical_hash(state),
            "artifact_sha256": {n: i["sha256"]
                                for n, i in self.artifacts.items()}}
        with self._locked():
            base = self._checkpoints_dir()
            os.makedirs(base, exist_ok=True)
            tmp_dir = os.path.join(base, ".tmp-" + cid)
            final_dir = os.path.join(base, cid)
            try:
                os.makedirs(os.path.join(tmp_dir, "artifacts"))
                for name in self.artifacts:
                    shutil.copyfile(os.path.join(self.path, "artifacts", name),
                                    os.path.join(tmp_dir, "artifacts", name))
                _atomic_write(os.path.join(tmp_dir, "manifest.json"),
                              json.dumps(manifest, indent=2,
                                         default=str).encode())
                os.replace(tmp_dir, final_dir)
                _fsync_dir(base)
            except Exception:
                shutil.rmtree(tmp_dir, ignore_errors=True)
                raise
        self.head_checkpoint = cid
        self.record_provenance("workspace.checkpoint",
                               {"checkpoint_id": cid, "label": label,
                                "state_sha256": manifest["state_sha256"]})
        self.save()
        return {"checkpoint_id": cid, "label": label,
                "branch": self.branch_name,
                "parent_checkpoint": manifest["parent_checkpoint"],
                "state_sha256": manifest["state_sha256"],
                "artifacts": len(self.artifacts), "path": final_dir}

    def _load_checkpoint(self, checkpoint_id):
        if not isinstance(checkpoint_id, str) \
                or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", checkpoint_id):
            raise ValidationError("invalid checkpoint_id")
        cdir = os.path.join(self._checkpoints_dir(), checkpoint_id)
        manifest_path = os.path.join(cdir, "manifest.json")
        if not os.path.isfile(manifest_path) or os.path.islink(cdir):
            raise NotFoundError(f"checkpoint {checkpoint_id} not found")
        with open(manifest_path) as fh:
            manifest = json.load(fh)
        if manifest.get("format") != _CHECKPOINT_FORMAT:
            raise ValidationError("checkpoint manifest format not recognised")
        if _canonical_hash(manifest.get("state")) != manifest.get("state_sha256"):
            raise ValidationError(
                "checkpoint state hash mismatch: checkpoint was modified")
        for name, digest in manifest.get("artifact_sha256", {}).items():
            if not _plain_name(name):
                raise ValidationError("checkpoint artifact name is unsafe")
            fpath = os.path.join(cdir, "artifacts", name)
            if os.path.islink(fpath) or not os.path.isfile(fpath):
                raise ValidationError(f"checkpoint artifact missing: {name}")
            with open(fpath, "rb") as fh:
                if _sha(fh.read()) != digest:
                    raise ValidationError(
                        f"checkpoint artifact hash mismatch: {name}")
        return cdir, manifest

    def list_checkpoints(self):
        base = self._checkpoints_dir()
        out = []
        if os.path.isdir(base):
            for entry in sorted(os.listdir(base)):
                mpath = os.path.join(base, entry, "manifest.json")
                if entry.startswith(".") or not os.path.isfile(mpath):
                    continue
                try:
                    with open(mpath) as fh:
                        m = json.load(fh)
                    out.append({"checkpoint_id": m.get("checkpoint_id", entry),
                                "label": m.get("label"),
                                "branch": m.get("branch"),
                                "parent_checkpoint": m.get("parent_checkpoint"),
                                "created_at": m.get("created_at"),
                                "state_sha256": m.get("state_sha256"),
                                "artifacts": len(m.get("artifact_sha256", {})),
                                "head": entry == self.head_checkpoint})
                except (OSError, ValueError):
                    out.append({"checkpoint_id": entry, "corrupt": True})
        out.sort(key=lambda c: c.get("created_at") or 0)
        return {"checkpoints": out, "count": len(out),
                "head_checkpoint": self.head_checkpoint,
                "branch": self.branch_name}

    def restore(self, checkpoint_id):
        """Restore content to a checkpoint; provenance stays append-only."""
        cdir, manifest = self._load_checkpoint(checkpoint_id)
        state = manifest["state"]
        with self._locked():
            artifacts_dir = os.path.join(self.path, "artifacts")
            os.makedirs(artifacts_dir, exist_ok=True)
            wanted = set(state.get("artifacts", {}))
            for name in wanted:
                dest = os.path.join(artifacts_dir, name)
                if os.path.islink(dest):
                    os.unlink(dest)
                with open(os.path.join(cdir, "artifacts", name), "rb") as fh:
                    _atomic_write(dest, fh.read())
            for name in list(os.listdir(artifacts_dir)):
                if name not in wanted and _plain_name(name):
                    fpath = os.path.join(artifacts_dir, name)
                    if os.path.isfile(fpath) or os.path.islink(fpath):
                        os.unlink(fpath)
        self.objectives = state.get("objectives", [])
        self.questions = state.get("questions", [])
        self.decisions = state.get("decisions", [])
        self.limitations = state.get("limitations", [])
        self.artifacts = state.get("artifacts", {})
        self.knowledge = KnowledgeStore.from_dict(state.get("knowledge", {}))
        self.head_checkpoint = checkpoint_id
        self.record_provenance("workspace.restore",
                               {"checkpoint_id": checkpoint_id,
                                "state_sha256": manifest["state_sha256"]})
        self.save()
        if not self.verify_artifacts()["all_ok"]:
            raise ValidationError("restore verification failed")
        return {"restored_checkpoint": checkpoint_id,
                "branch": self.branch_name,
                "artifacts": len(self.artifacts), "verified": True}

    def branch(self, name, dest_path=None, from_checkpoint=None):
        """Fork an independent workspace with new id + recorded lineage."""
        if not isinstance(name, str) or not _BRANCH_RE.match(name):
            raise ValidationError(
                "branch name must match [A-Za-z0-9][A-Za-z0-9._-]{0,63}")
        if any(b.get("name") == name for b in self.branches):
            raise ValidationError(f"branch {name} already exists")
        if dest_path is None:
            dest_path = self.path.rstrip(os.sep) + "-" + name
        dest_abs = os.path.abspath(dest_path)
        if dest_abs == self.path or dest_abs.startswith(self.path + os.sep):
            raise ValidationError(
                "branch destination must be outside the source workspace")
        if os.path.exists(os.path.join(dest_abs, "sia-workspace.json")):
            raise ValidationError(f"destination already a workspace: {dest_abs}")
        checkpoint_id = from_checkpoint or self.checkpoint(
            label=f"branch-point:{name}")["checkpoint_id"]
        cdir, manifest = self._load_checkpoint(checkpoint_id)
        state = manifest["state"]
        os.makedirs(os.path.join(dest_abs, "artifacts"), exist_ok=True)
        src_cp = self._checkpoints_dir()
        if os.path.isdir(src_cp):
            shutil.copytree(src_cp, os.path.join(dest_abs, "checkpoints"),
                            symlinks=False,
                            ignore=shutil.ignore_patterns(".tmp-*"))
        for art_name in state.get("artifacts", {}):
            shutil.copyfile(os.path.join(cdir, "artifacts", art_name),
                            os.path.join(dest_abs, "artifacts", art_name))
        fork = Workspace(dest_abs, self.name)
        fork.objectives = list(state.get("objectives", []))
        fork.questions = list(state.get("questions", []))
        fork.decisions = list(state.get("decisions", []))
        fork.limitations = list(state.get("limitations", []))
        fork.artifacts = dict(state.get("artifacts", {}))
        fork.knowledge = KnowledgeStore.from_dict(state.get("knowledge", {}))
        fork.branch_name = name
        fork.parent_workspace_id = self.id
        fork.branched_from_checkpoint = checkpoint_id
        fork.head_checkpoint = checkpoint_id
        fork.provenance = list(self.provenance)
        fork.record_provenance("workspace.branch",
                               {"branch": name, "parent_workspace_id": self.id,
                                "from_checkpoint": checkpoint_id})
        fork.save()
        self.branches.append({"name": name, "path": dest_abs,
                              "workspace_id": fork.id,
                              "checkpoint_id": checkpoint_id,
                              "created_at": time.time()})
        self.record_provenance("workspace.branch_created",
                               {"branch": name, "path": dest_abs,
                                "checkpoint_id": checkpoint_id})
        self.save()
        return {"branch": name, "path": dest_abs, "workspace_id": fork.id,
                "parent_workspace_id": self.id,
                "from_checkpoint": checkpoint_id}

    def compare_checkpoints(self, checkpoint_a, checkpoint_b):
        _, ma = self._load_checkpoint(checkpoint_a)
        _, mb = self._load_checkpoint(checkpoint_b)
        a, b = ma["artifact_sha256"], mb["artifact_sha256"]
        return {"checkpoint_a": checkpoint_a, "checkpoint_b": checkpoint_b,
                "artifacts_added": sorted(set(b) - set(a)),
                "artifacts_removed": sorted(set(a) - set(b)),
                "artifacts_changed": sorted(
                    n for n in set(a) & set(b) if a[n] != b[n]),
                "decisions_a": len(ma["state"].get("decisions", [])),
                "decisions_b": len(mb["state"].get("decisions", [])),
                "same_state": ma["state_sha256"] == mb["state_sha256"]}

    def prune_checkpoints(self, keep_last):
        """Explicit retention only; head checkpoint is always kept."""
        if not isinstance(keep_last, int) or isinstance(keep_last, bool) \
                or keep_last < 0:
            raise ValidationError("keep_last must be a non-negative integer")
        listed = self.list_checkpoints()["checkpoints"]
        keep = {c["checkpoint_id"] for c in listed[-keep_last:]} \
            if keep_last else set()
        if self.head_checkpoint:
            keep.add(self.head_checkpoint)
        removed = []
        for c in listed:
            if c["checkpoint_id"] not in keep:
                shutil.rmtree(os.path.join(self._checkpoints_dir(),
                                           c["checkpoint_id"]),
                              ignore_errors=True)
                removed.append(c["checkpoint_id"])
        if removed:
            self.record_provenance("workspace.checkpoints_pruned",
                                   {"removed": removed, "keep_last": keep_last})
            self.save()
        return {"removed": removed, "kept": sorted(keep)}

    # ----- portability -----
    def export_zip(self, dest_path):
        dest_abs = os.path.abspath(dest_path)
        if dest_abs.startswith(self.path + os.sep):
            raise ValidationError(
                "export destination must be outside the workspace")
        self.save()
        skipped_symlinks = []
        with zipfile.ZipFile(dest_abs, "w", zipfile.ZIP_DEFLATED) as zf:
            for root, dirs, files in os.walk(self.path):
                dirs[:] = [d for d in dirs
                           if not os.path.islink(os.path.join(root, d))]
                for fn in files:
                    if fn == ".sia-lock":
                        continue
                    full = os.path.join(root, fn)
                    # never follow symlinks out of the workspace on export
                    if os.path.islink(full):
                        skipped_symlinks.append(
                            os.path.relpath(full, self.path))
                        continue
                    zf.write(full, os.path.relpath(full, self.path))
        with open(dest_abs, "rb") as fh:
            digest = _sha(fh.read())
        return {"path": dest_abs, "sha256": digest,
                "artifacts": len(self.artifacts),
                "skipped_symlinks": skipped_symlinks}

    @classmethod
    def import_zip(cls, zip_path, dest_path):
        if os.path.exists(os.path.join(dest_path, "sia-workspace.json")):
            raise ValidationError(f"destination already a workspace: {dest_path}")
        dest_abs = os.path.abspath(dest_path)
        created_dest = not os.path.exists(dest_abs)
        os.makedirs(dest_abs, exist_ok=True)
        try:
            with zipfile.ZipFile(zip_path) as zf:
                infos = zf.infolist()
                if len(infos) > _MAX_IMPORT_MEMBERS:
                    raise ValidationError(
                        f"archive exceeds {_MAX_IMPORT_MEMBERS} members")
                seen, total = set(), 0
                for info in infos:
                    member = info.filename
                    if member in seen:
                        raise ValidationError(
                            f"duplicate member in archive: {member}")
                    seen.add(member)
                    target = os.path.abspath(os.path.join(dest_abs, member))
                    if not target.startswith(dest_abs + os.sep) \
                            and target != dest_abs:
                        raise ValidationError(f"unsafe path in archive: {member}")
                    # Link/device/fifo members rejected: a symlink member
                    # followed by a member beneath it writes outside dest
                    # despite the name check. Workspaces are plain files.
                    mode = (info.external_attr >> 16) & 0o170000
                    if mode not in (0, 0o100000, 0o040000):
                        raise ValidationError(
                            f"non-regular member not allowed: {member}")
                    total += info.file_size
                    if total > _MAX_IMPORT_BYTES:
                        raise ValidationError(
                            "archive expands beyond 512 MiB cap")
                zf.extractall(dest_abs)
            ws = cls.open(dest_abs)
            check = ws.verify_artifacts()
            if not check["all_ok"]:
                raise ValidationError(
                    f"artifact integrity check failed after import: {check}")
        except Exception:
            # Rejected import leaves no half-extracted pseudo-workspace.
            if created_dest:
                shutil.rmtree(dest_abs, ignore_errors=True)
            raise
        ws.record_provenance("workspace.import", {"from": str(zip_path)})
        ws.save()
        return ws
