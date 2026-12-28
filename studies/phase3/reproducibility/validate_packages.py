#!/usr/bin/env python3
"""Validate every Phase III study reproducibility package.

Checks per study directory: required files present, SHA-256 manifest
verifies, RO-Crate parses and lists files, PROV parses with
activities, config carries seeds, environment carries the commit-SHA
placeholder (honest: no local .git), results carry negative results
and dataset hashes, report exists. Exit 1 on any failure.
Usage: PYTHONPATH=src python3 studies/phase3/reproducibility/validate_packages.py
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from common import verify_sha_manifest  # noqa: E402

REQUIRED = ["run_study.py", "REPORT.md", "config.json", "results.json",
            "evidence.json", "execution_graph.json", "environment.json",
            "study_meta.json", "run.log",
            "reproducibility/package.json",
            "reproducibility/manifest.sha256",
            "reproducibility/ro-crate-metadata.json",
            "reproducibility/prov.json"]


def validate(study_dir):
    problems = []
    for rel in REQUIRED:
        if not os.path.exists(os.path.join(study_dir, rel)):
            problems.append(f"missing {rel}")
    if problems:
        return problems
    ok, probs = verify_sha_manifest(study_dir)
    if not ok:
        problems += probs
    crate = json.load(open(os.path.join(
        study_dir, "reproducibility/ro-crate-metadata.json")))
    if not crate.get("@graph"):
        problems.append("RO-Crate @graph empty")
    prov = json.load(open(os.path.join(
        study_dir, "reproducibility/prov.json")))
    if not prov.get("activity"):
        problems.append("PROV has no activities")
    if not prov.get("entity"):
        problems.append("PROV has no entities")
    config = json.load(open(os.path.join(study_dir, "config.json")))
    if "seeds" not in config:
        problems.append("config.json lacks seeds")
    env = json.load(open(os.path.join(study_dir, "environment.json")))
    if "COMMIT_SHA_PLACEHOLDER" not in str(env.get("commit_sha", "")):
        problems.append("environment commit_sha is not the honest "
                        "placeholder")
    results = json.load(open(os.path.join(study_dir, "results.json")))
    if "negative_results" not in results:
        problems.append("results.json lacks negative_results")
    if "dataset_sha256" not in results:
        problems.append("results.json lacks dataset_sha256")
    graph = json.load(open(os.path.join(study_dir,
                                        "execution_graph.json")))
    if graph.get("tool_count", 0) == 0:
        problems.append("execution graph has no tool invocations")
    return problems


def main():
    phase3 = os.path.join(HERE, "..")
    dirs = sorted(d for d in glob.glob(os.path.join(phase3, "0*_*/"))
                  if os.path.isdir(d))
    all_ok = True
    for d in dirs:
        problems = validate(d)
        status = "OK" if not problems else f"FAIL {problems}"
        print(f"{os.path.basename(os.path.dirname(d))}: {status}")
        all_ok = all_ok and not problems
    print(f"packages: {len(dirs)}, all_ok={all_ok}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
