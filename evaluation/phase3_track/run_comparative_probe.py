#!/usr/bin/env python3
"""Phase III comparative probe: what is actually installed/runnable here
at zero cost, tested; everything else is docs-based and labelled so.
Also validates Sia's RO-Crate export structure and nbformat notebook
round-trip (the only Jupyter-ecosystem component present)."""
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

SYSTEMS = {
    "MLflow": (["mlflow"], ["mlflow"]),
    "DVC": (["dvc"], ["dvc"]),
    "Snakemake": (["snakemake"], ["snakemake"]),
    "Nextflow": (["nextflow"], ["nextflow"]),
    "AiiDA": (["aiida", "verdi"], ["aiida"]),
    "REANA": (["reana-client"], ["reana_client"]),
    "Jupyter": (["jupyter"], ["jupyterlab", "notebook", "nbformat"]),
    "RO-Crate": (["rocrate"], ["rocrate"]),
    "prior autonomous research systems": ([], ["prior_autonomous_system"]),
    "FunSearch": ([], ["funsearch"]),
    "AlphaEvolve": ([], ["alphaevolve"]),
    "PySR": (["julia"], ["pysr"]),
}


def main():
    out = {"generated_at_iso": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                             time.gmtime()),
           "systems": {}}
    for name, (bins, mods) in SYSTEMS.items():
        out["systems"][name] = {
            "binaries": {b: shutil.which(b) for b in bins},
            "python_modules": {m: bool(importlib.util.find_spec(m))
                               for m in mods},
        }
        out["systems"][name]["installed"] = any(
            out["systems"][name]["binaries"].values()) or any(
            out["systems"][name]["python_modules"].values())
    print(json.dumps(out["systems"], indent=2))

    # --- actually tested: nbformat (Jupyter notebook file format) ---
    tested = {}
    try:
        import nbformat
        nb = nbformat.v4.new_notebook()
        nb.cells.append(nbformat.v4.new_markdown_cell(
            "# BCG pooling via Sia (host agent is the scientist)"))
        nb.cells.append(nbformat.v4.new_code_cell(
            "from sia import SiaLab\n"
            "lab = SiaLab()\n"
            "lab.invoke('sia.meta.pool', {'effects': [-0.94, -1.67],"
            " 'variances': [0.36, 0.21]})"))
        nbformat.validate(nb)
        text = nbformat.writes(nb)
        back = nbformat.reads(text, as_version=4)
        tested["nbformat_notebook_roundtrip"] = {
            "nbformat_version": nbformat.__version__,
            "cells": len(back.cells), "validated": True,
            "note": "Notebook FORMAT tested. JupyterLab/Notebook server "
                    "and kernel execution NOT tested: not installed."}
    except Exception as e:
        tested["nbformat_notebook_roundtrip"] = {"error": str(e)}

    # --- actually tested: Sia RO-Crate export vs spec 1.1 structure ---
    from sia import SiaLab
    lab = SiaLab(root=ROOT)
    tmp = tempfile.mkdtemp(prefix="sia-crate-")
    lab.create_workspace(os.path.join(tmp, "ws"), "crate-probe",
                         "RO-Crate structural check")
    lab.invoke("sia.artifact.add",
               {"name": "result.json", "content": "{\"estimate\": -0.436}"})
    crate = lab.workspace.ro_crate()
    graph = {e["@id"]: e for e in crate["@graph"]}
    checks = {
        "context_is_ro_crate_1_1":
            crate["@context"] == "https://w3id.org/ro/crate/1.1/context",
        "metadata_descriptor_present":
            graph.get("ro-crate-metadata.json", {}).get("about")
            == {"@id": "./"},
        "conforms_to_1_1":
            graph.get("ro-crate-metadata.json", {}).get("conformsTo")
            == {"@id": "https://w3id.org/ro/crate/1.1"},
        "root_dataset_present":
            graph.get("./", {}).get("@type") == "Dataset",
        "has_part_lists_artifact":
            {"@id": "artifacts/result.json"}
            in graph.get("./", {}).get("hasPart", []),
        "artifact_entity_with_hash":
            len(graph.get("artifacts/result.json", {}).get("sha256", ""))
            == 64,
        "metadata_file_on_disk":
            os.path.exists(os.path.join(tmp, "ws",
                                        "ro-crate-metadata.json")),
    }
    tested["sia_ro_crate_export"] = {
        "checks": checks, "all_passed": all(checks.values()),
        "gaps_vs_full_spec": [
            "No ro-crate-preview.html (optional in spec).",
            "No contextual entities (Person/Organization/SoftwareApplication) "
            "beyond the root Dataset.",
            "sha256 is a Sia extension property, not core RO-Crate 1.1.",
            "Not validated with the reference ro-crate validator "
            "(not installed); structural self-check only.",
        ]}
    out["actually_tested"] = tested
    with open(os.path.join(HERE, "COMPARATIVE_PROBE_RESULTS.json"),
              "w") as fh:
        json.dump(out, fh, indent=2)
    print(json.dumps(tested, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
