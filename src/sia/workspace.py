"""Portable research workspaces: create/open/export/import with integrity
hashes, W3C-PROV-style provenance, and RO-Crate metadata."""
from __future__ import annotations

import hashlib
import io
import json
import os
import time
import uuid
import zipfile

from .errors import ValidationError, NotFoundError
from .research import KnowledgeStore


def _sha(data: bytes):
    return hashlib.sha256(data).hexdigest()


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
        ws = cls(path, meta.get("name"))
        ws.id = meta["id"]; ws.created_at = meta["created_at"]
        ws.objectives = meta.get("objectives", [])
        ws.questions = meta.get("questions", [])
        ws.decisions = meta.get("decisions", [])
        ws.limitations = meta.get("limitations", [])
        ws.artifacts = meta.get("artifacts", {})
        ws.provenance = meta.get("provenance", [])
        ws.knowledge = KnowledgeStore.from_dict(meta.get("knowledge", {}))
        return ws

    def save(self):
        os.makedirs(os.path.join(self.path, "artifacts"), exist_ok=True)
        meta = self.to_dict()
        # atomic replace: a crash mid-write must not corrupt the workspace
        for name, payload in (("sia-workspace.json", meta),
                              ("ro-crate-metadata.json", self.ro_crate())):
            tmp = os.path.join(self.path, name + ".tmp")
            with open(tmp, "w") as fh:
                json.dump(payload, fh, indent=2, default=str)
            os.replace(tmp, os.path.join(self.path, name))
        return meta

    def to_dict(self):
        return {"id": self.id, "name": self.name, "path": self.path,
                "created_at": self.created_at,
                "objectives": self.objectives, "questions": self.questions,
                "decisions": self.decisions, "limitations": self.limitations,
                "artifacts": self.artifacts, "provenance": self.provenance,
                "knowledge": self.knowledge.to_dict(),
                "format": "sia-workspace/1.0"}

    # ----- content -----
    def add_artifact(self, name, content):
        if "/" in name or "\\" in name or name.startswith(".") \
                or name in ("", "..") or os.path.isabs(name):
            raise ValidationError("artifact name must be a plain filename")
        data = content.encode() if isinstance(content, str) else bytes(content)
        dest = os.path.join(self.path, "artifacts", name)
        with open(dest, "wb") as fh:
            fh.write(data)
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
            if not os.path.exists(dest):
                report[name] = {"ok": False, "reason": "missing"}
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

    def prov_json(self):
        """W3C PROV-JSON-shaped export."""
        entities = {f"sia:artifact/{n}": {"prov:type": "sia:Artifact",
                                          "sia:sha256": i["sha256"]}
                    for n, i in self.artifacts.items()}
        activities = {}
        associations = {}
        for rec in self.provenance:
            aid = f"sia:activity/{rec['id']}"
            activities[aid] = {"prov:type": rec["activity"],
                               "prov:startTime": rec["timestamp"]}
            associations[f"sia:assoc/{rec['id']}"] = {
                "prov:activity": aid, "prov:agent": f"sia:agent/{rec['agent']}"}
        return {"prefix": {"prov": "http://www.w3.org/ns/prov#",
                           "sia": "https://sia-research.example/ns#"},
                "entity": entities, "activity": activities,
                "agent": {"sia:agent/host-agent": {"prov:type": "prov:Agent"}},
                "wasAssociatedWith": associations}

    def ro_crate(self):
        graph = [
            {"@id": "ro-crate-metadata.json", "@type": "CreativeWork",
             "about": {"@id": "./"},
             "conformsTo": {"@id": "https://w3id.org/ro/crate/1.1"}},
            {"@id": "./", "@type": "Dataset", "name": self.name,
             "description": "; ".join(self.objectives) or "Sia research workspace",
             "hasPart": [{"@id": f"artifacts/{n}"} for n in self.artifacts]},
        ]
        for name, info in self.artifacts.items():
            graph.append({"@id": f"artifacts/{name}", "@type": "File",
                          "contentSize": str(info["bytes"]),
                          "sha256": info["sha256"]})
        return {"@context": "https://w3id.org/ro/crate/1.1/context",
                "@graph": graph}

    # ----- portability -----
    def export_zip(self, dest_path):
        self.save()
        skipped_symlinks = []
        with zipfile.ZipFile(dest_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for root, _dirs, files in os.walk(self.path):
                for fn in files:
                    full = os.path.join(root, fn)
                    # never follow symlinks out of the workspace on export
                    if os.path.islink(full):
                        skipped_symlinks.append(
                            os.path.relpath(full, self.path))
                        continue
                    zf.write(full, os.path.relpath(full, self.path))
        with open(dest_path, "rb") as fh:
            digest = _sha(fh.read())
        return {"path": os.path.abspath(dest_path), "sha256": digest,
                "artifacts": len(self.artifacts),
                "skipped_symlinks": skipped_symlinks}

    @classmethod
    def import_zip(cls, zip_path, dest_path):
        if os.path.exists(os.path.join(dest_path, "sia-workspace.json")):
            raise ValidationError(f"destination already a workspace: {dest_path}")
        os.makedirs(dest_path, exist_ok=True)
        dest_abs = os.path.abspath(dest_path)
        with zipfile.ZipFile(zip_path) as zf:
            total = 0
            for info in zf.infolist():
                member = info.filename
                target = os.path.abspath(os.path.join(dest_abs, member))
                if not target.startswith(dest_abs + os.sep) \
                        and target != dest_abs:
                    raise ValidationError(f"unsafe path in archive: {member}")
                # A symlink member followed by a member beneath it would
                # write outside dest despite the name check above
                # (extractall creates the link, then follows it). Reject
                # link members outright; workspaces contain plain files.
                mode = (info.external_attr >> 16) & 0o170000
                if mode == 0o120000:
                    raise ValidationError(
                        f"symlink member not allowed in archive: {member}")
                total += info.file_size
                if total > 512 * 1024 * 1024:
                    raise ValidationError(
                        "archive expands beyond 512 MiB cap")
            zf.extractall(dest_abs)
        ws = cls.open(dest_abs)
        check = ws.verify_artifacts()
        if not check["all_ok"]:
            raise ValidationError(
                f"artifact integrity check failed after import: {check}")
        ws.record_provenance("workspace.import", {"from": zip_path})
        ws.save()
        return ws
