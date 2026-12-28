#!/usr/bin/env python3
"""Sia example — the host agent is the scientist; Sia provides instruments.
Run from the repo root:  PYTHONPATH=src python3 examples/workspace_export.py
(or after `pip install -e .`, from anywhere)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from sia import SiaLab

lab = SiaLab()

"""Create a workspace in /tmp, add an artifact, export a zip, verify hashes.
sia.workspace.create / sia.artifacts.export are SRP protocol operations, not
invoke tools; here they are driven through dispatch() exactly as a remote
agent would."""
import os, tempfile
from sia.lab import dispatch
base = tempfile.mkdtemp(prefix="sia-example-workspace-")
ws_path = os.path.join(base, "example-study")
created = dispatch(lab, "sia.workspace.create",
                   {"path": ws_path, "name": "example-study",
                    "objective": "Demonstrate portable workspace"})
assert created["ok"], created
print("workspace:", created["result"]["name"], "at", ws_path)
lab.invoke("sia.artifact.add", {"name": "notes.txt",
                                "content": "Example artifact content.\n"})
verify = lab.invoke("sia.artifact.verify", {})["result"]
print("artifact integrity all_ok:", verify["all_ok"])
dest = os.path.join(base, "example-study.zip")
exported = dispatch(lab, "sia.artifacts.export", {"dest_path": dest})
assert exported["ok"], exported
print("export:", exported["result"])
caps = lab.capabilities()
print("capabilities:", caps["engines"], "engines,", caps["tools"], "tools, version", caps["version"])
