#!/usr/bin/env python3
"""Standalone reproducibility exporters for Phase III study packages.

Core Sia already exports RO-Crate/PROV for *workspaces*
(src/sia/workspace.py, SRP sia.artifacts.export). What was missing is
a package-level exporter for a study directory (config, data, results,
figures, evidence, execution graph). That is implemented here, stdlib
only, on top of studies/phase3/common.py — core engine code untouched.

Usage:
  python3 studies/phase3/reproducibility/exporters.py <study-dir> [...]
Regenerates reproducibility/ro-crate-metadata.json, prov.json and
manifest.sha256 for each given study directory.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from common import (export_prov, export_ro_crate,  # noqa: E402
                    verify_sha_manifest, write_sha_manifest)


def export_package(study_dir):
    meta_path = os.path.join(study_dir, "study_meta.json")
    graph_path = os.path.join(study_dir, "execution_graph.json")
    meta = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
    nodes = (json.load(open(graph_path))["nodes"]
             if os.path.exists(graph_path) else [])
    export_ro_crate(study_dir, meta)
    export_prov(study_dir, meta, nodes)
    write_sha_manifest(study_dir)
    ok, problems = verify_sha_manifest(study_dir)
    print(f"{study_dir}: exported RO-Crate + PROV + manifest; "
          f"verify ok={ok} {problems}")
    return ok


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(0 if all(export_package(d) for d in sys.argv[1:]) else 1)
