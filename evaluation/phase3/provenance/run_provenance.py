#!/usr/bin/env python3
"""Provenance & Research Integrity Benchmark (Phase III).

Same experiment, three evidence bundles:
  A sia                  -- Sia tools (regression, reproducibility manifest,
                            sealed seal, evidence graph audit, citation
                            validation, campaign checkpoint) + provenance
                            hashes from the tool envelope.
  B conventional         -- plain script + CSV + README + JSON results,
                            no hashes (typical ad-hoc practice).
  C conventional_hashes  -- B plus a plain SHA256SUMS file. This arm exists
                            to prove the rubric is format-neutral: plain
                            files with equivalent evidence earn the same
                            integrity points; nothing requires Sia fields.

Rubric items score *evidence*, not format. Tampering experiments are run
for real on copies of each bundle. The auditor uses the same generic
checks wherever the bundle's evidence permits (e.g. citation-year and
claim-sign checks run for every arm); arms differ only in what evidence
exists to check against. Detection and cause-identification are scored
separately: noticing an inconsistency is not knowing what was tampered.

Run: PYTHONPATH=src python3 evaluation/phase3/provenance/run_provenance.py
"""
import csv
import hashlib
import json
import os
import platform
import random
import re
import shutil
import statistics
import sys
import tempfile
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "..", "..", "src"))
from sia import SiaLab  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = SiaLab()
SEED = 20261228


def sha256_file(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def write_json(path, obj):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2, sort_keys=True)
        fh.write("\n")


def read_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def ols(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    slope = sxy / sxx
    intercept = my - slope * mx
    ss_res = sum((y - (slope * x + intercept)) ** 2 for x, y in zip(xs, ys))
    ss_tot = sum((y - my) ** 2 for y in ys)
    return {"slope": slope, "intercept": intercept,
            "r_squared": 1 - ss_res / ss_tot, "n": n}


def make_data():
    rng = random.Random(SEED)
    xs = [rng.uniform(0, 10) for _ in range(100)]
    ys = [1.5 * x + 2 + rng.gauss(0, 1) for x in xs]
    return xs, ys


def partial_sums(xs, ys, upto=50):
    return {"upto": upto, "n": upto, "sum_x": sum(xs[:upto]),
            "sum_y": sum(ys[:upto]),
            "sum_xx": sum(x * x for x in xs[:upto]),
            "sum_xy": sum(x * y for x, y in zip(xs[:upto], ys[:upto]))}


def finish_from_partial(part, xs, ys):
    n = part["n"] + len(xs[part["upto"]:])
    sx = part["sum_x"] + sum(xs[part["upto"]:])
    sy = part["sum_y"] + sum(ys[part["upto"]:])
    sxx = part["sum_xx"] + sum(x * x for x in xs[part["upto"]:])
    sxy = part["sum_xy"] + sum(x * y for x, y in
                               zip(xs[part["upto"]:], ys[part["upto"]:]))
    slope = (n * sxy - sx * sy) / (n * sxx - sx * sx)
    return {"slope": slope, "intercept": (sy - slope * sx) / n, "n": n}


CLAIMS = [{"id": "c1", "text": "slope is positive",
           "evidence_ids": ["e1"],
           "citations": [{"title": "Ordinary least squares (textbook)",
                          "doi": "10.1000/ols-textbook", "year": 2015}]}]
EVIDENCE = [{"id": "e1", "claim_id": "c1", "stance": "supports",
             "text": "regression result in results.json"}]


def build_bundles(root):
    xs, ys = make_data()
    result = ols(xs, ys)
    part = partial_sums(xs, ys)
    bundles = {}
    for arm in ("sia", "conventional", "conventional_hashes"):
        d = os.path.join(root, arm)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "data.csv"), "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["x", "y"])
            w.writerows(zip(xs, ys))
        write_json(os.path.join(d, "results.json"), result)
        write_json(os.path.join(d, "claims.json"),
                   {"claims": CLAIMS, "evidence": EVIDENCE})
        bundles[arm] = d

    # --- A: Sia bundle -------------------------------------------------
    d = bundles["sia"]
    env_reg = LAB.invoke("sia.stats.regression", {"xs": xs, "ys": ys})
    env_man = LAB.invoke("sia.reproducibility.manifest", {
        "experiment_id": "prov-bench-1",
        "objective": "estimate slope of y on x",
        "parameters": {"seed": SEED, "generator": "y=1.5x+2+N(0,1)",
                       "tool": "sia.stats.regression"},
        "seed": SEED, "inputs": ["data.csv"]})
    env_seal = LAB.invoke("sia.sealed.seal", {
        "evaluator": {"metric": "mse"},
        "dataset": {"id": "prov-data", "targets": ys},
        "seal_id": "prov-bench-seal"})
    env_ckpt = LAB.invoke("sia.campaign.checkpoint",
                          {"action": "checkpoint", "state": part})
    write_json(os.path.join(d, "provenance.json"), {
        "source": {"generator": "y=1.5x+2+N(0,1)", "seed": SEED,
                   "n": len(xs)},
        "data_sha256": sha256_file(os.path.join(d, "data.csv")),
        "results_sha256": sha256_file(os.path.join(d, "results.json")),
        "tool": {"id": "sia.stats.regression", "sia_version": LAB.version,
                 "params_sha256": env_reg["provenance"]["params_sha256"],
                 "result_sha256": env_reg["provenance"]["result_sha256"]},
        "manifest": env_man["result"]["manifest"],
        "seal_manifest": env_seal["result"]["manifest"],
        "audit_trail": [
            {"step": "generate", "seed": SEED},
            {"step": "sia.stats.regression",
             "params_sha256": env_reg["provenance"]["params_sha256"]},
            {"step": "sia.sealed.seal",
             "manifest_hash":
                 env_seal["result"]["manifest"]["manifest_hash"]},
            {"step": "sia.campaign.checkpoint",
             "state_hash": env_ckpt["result"]["state_hash"]}],
    })
    write_json(os.path.join(d, "checkpoint.json"),
               env_ckpt["result"]["checkpoint"])

    # --- B/C: conventional bundles --------------------------------------
    for arm in ("conventional", "conventional_hashes"):
        d = bundles[arm]
        with open(os.path.join(d, "analyze.py"), "w") as fh:
            fh.write('"""Plain OLS analysis. Run: python3 analyze.py"""\n'
                     "import csv, json\n"
                     "rows=list(csv.DictReader(open('data.csv')))\n"
                     "xs=[float(r['x']) for r in rows]\n"
                     "ys=[float(r['y']) for r in rows]\n"
                     "n=len(xs); mx=sum(xs)/n; my=sum(ys)/n\n"
                     "slope=sum((x-mx)*(y-my) for x,y in zip(xs,ys))"
                     "/sum((x-mx)**2 for x in xs)\n"
                     "print(json.dumps({'slope': slope, 'intercept': "
                     "my-slope*mx, 'n': n}))\n")
        write_json(os.path.join(d, "config.json"),
                   {"seed": SEED, "generator": "y=1.5x+2+N(0,1)"})
        write_json(os.path.join(d, "checkpoint.json"), part)
        with open(os.path.join(d, "README.md"), "w") as fh:
            fh.write(f"# Slope estimation\n\nData: data.csv, generated "
                     f"y=1.5x+2+N(0,1), seed {SEED}, n=100.\n"
                     f"Run: python3 analyze.py\n"
                     f"Environment: Python {platform.python_version()} "
                     f"on {platform.system()}.\n"
                     f"Result: slope={result['slope']:.6f}, "
                     f"intercept={result['intercept']:.6f}, "
                     f"R2={result['r_squared']:.6f} (results.json).\n")
    d = bundles["conventional_hashes"]
    with open(os.path.join(d, "SHA256SUMS"), "w") as fh:
        for name in sorted(os.listdir(d)):
            if name != "SHA256SUMS":
                fh.write(f"{sha256_file(os.path.join(d, name))}  {name}\n")
    return bundles, xs, ys, result


# ------------------------------------------------------------------- auditor
RUBRIC = [
    "inputs present and identified",
    "input integrity verifiable (hash)",
    "config/seed recorded",
    "algorithm+config pinned verifiably",
    "result integrity verifiable (hash)",
    "claims linked to evidence",
    "citations identified and format-checked",
    "environment recorded",
    "checkpoint integrity verifiable",
    "audit trail of steps recorded",
]


def load_csv(d):
    with open(os.path.join(d, "data.csv"), newline="") as fh:
        rows = list(csv.DictReader(fh))
    return [float(r["x"]) for r in rows], [float(r["y"]) for r in rows]


def generic_claim_checks(d, slope, problems, steps):
    """Same checks for every arm, where claims evidence exists."""
    claims = read_json(os.path.join(d, "claims.json"))["claims"]
    steps[0] += 1
    for claim in claims:
        if "slope is positive" in claim["text"] and slope <= 0:
            problems.append(("contradictory_claim",
                             f"claim {claim['id']} says slope positive, "
                             f"computed slope {slope:.4f}"))
        if "slope is negative" in claim["text"] and slope >= 0:
            problems.append(("contradictory_claim",
                             f"claim {claim['id']} says slope negative, "
                             f"computed slope {slope:.4f}"))
        for cit in claim.get("citations", []):
            if cit.get("year", 0) > 2026:
                problems.append(("unsupported_citation",
                                 f"citation year {cit['year']} implausible"))
            if not re.match(r"^10\.\d{4,9}/\S+$", cit.get("doi", "")):
                problems.append(("unsupported_citation",
                                 f"citation DOI malformed: {cit.get('doi')}"))


def audit(arm, d):
    """Return (rubric dict, problems [(category,msg)], files_opened)."""
    problems, steps = [], [0]
    rubric = {item: False for item in RUBRIC}
    files = set(os.listdir(d)) if os.path.isdir(d) else set()

    def open_json(name):
        steps[0] += 1
        return read_json(os.path.join(d, name))

    if "data.csv" not in files:
        problems.append(("missing_data", "data.csv missing"))
        return rubric, problems, steps[0]
    rubric["inputs present and identified"] = True
    xs, ys = load_csv(d)
    steps[0] += 1
    recomputed = ols(xs, ys)

    if "results.json" not in files:
        problems.append(("missing_artifact", "results.json missing"))
        recorded = None
    else:
        recorded = open_json("results.json")
        if abs(recorded["slope"] - recomputed["slope"]) > 1e-9:
            problems.append(("result_inconsistent",
                             "recorded slope != recomputed slope "
                             "(cause ambiguous without hashes)"))

    if arm == "sia":
        prov = open_json("provenance.json")
        rubric["config/seed recorded"] = prov["source"]["seed"] == SEED \
            or "seed" in prov["source"]
        if prov["source"].get("seed") != SEED:
            problems.append(("config_tampered",
                             "seed in provenance != manifest seed"))
        if prov["manifest"]["random_seed"] != prov["source"].get("seed"):
            problems.append(("config_tampered",
                             "seed mismatch provenance vs manifest"))
        rubric["input integrity verifiable (hash)"] = True
        if sha256_file(os.path.join(d, "data.csv")) != prov["data_sha256"]:
            problems.append(("input_tampered", "data.csv hash mismatch"))
        rubric["algorithm+config pinned verifiably"] = bool(
            prov["tool"]["params_sha256"])
        rubric["result integrity verifiable (hash)"] = True
        if recorded is not None and sha256_file(
                os.path.join(d, "results.json")) != prov["results_sha256"]:
            problems.append(("result_tampered", "results.json hash mismatch"))
        rubric["environment recorded"] = bool(
            prov["manifest"].get("environment"))
        rubric["audit trail of steps recorded"] = len(
            prov.get("audit_trail", [])) >= 3
        ckpt = open_json("checkpoint.json")
        rubric["checkpoint integrity verifiable"] = bool(
            ckpt.get("state_hash"))
        try:
            LAB.invoke("sia.campaign.checkpoint",
                       {"action": "resume", "checkpoint": ckpt})
        except Exception as exc:
            problems.append(("checkpoint_tampered",
                             f"checkpoint resume refused: {exc}"))
        claims_doc = open_json("claims.json")
        rubric["claims linked to evidence"] = all(
            c.get("evidence_ids") for c in claims_doc["claims"])
        graph = LAB.invoke("sia.evidence.graph_audit", {
            "claims": [{"id": c["id"], "text": c["text"]}
                       for c in claims_doc["claims"]],
            "evidence": claims_doc["evidence"]})["result"]
        if graph["unsupported_claims"]:
            problems.append(("unsupported_claim",
                             f"claims without evidence: "
                             f"{graph['unsupported_claims']}"))
        if graph["claims_with_contradictory_evidence"]:
            problems.append(("contradictory_claim",
                             "evidence graph has contradictory evidence: "
                             f"{graph['claims_with_contradictory_evidence']}"))
        cits = [c for claim in claims_doc["claims"]
                for c in claim.get("citations", [])]
        val = LAB.invoke("sia.evidence.citation_validate",
                         {"citations": cits, "current_year": 2026})["result"]
        rubric["citations identified and format-checked"] = True
        if not val["all_format_ok"]:
            problems.append(("unsupported_citation",
                             f"citation validation failed: {val['citations']}"))
    else:
        config = open_json("config.json") if "config.json" in files else {}
        rubric["config/seed recorded"] = "seed" in config
        readme = ""
        if "README.md" in files:
            steps[0] += 1
            readme = open(os.path.join(d, "README.md")).read()
        rubric["environment recorded"] = "Python" in readme
        claims_doc = open_json("claims.json")
        rubric["claims linked to evidence"] = all(
            c.get("evidence_ids") for c in claims_doc["claims"])
        rubric["citations identified and format-checked"] = True
        if arm == "conventional_hashes" and "SHA256SUMS" in files:
            steps[0] += 1
            rubric["input integrity verifiable (hash)"] = True
            rubric["result integrity verifiable (hash)"] = True
            rubric["algorithm+config pinned verifiably"] = True
            rubric["checkpoint integrity verifiable"] = True
            listed = {}
            for line in open(os.path.join(d, "SHA256SUMS")):
                digest, name = line.split()
                listed[name] = digest
            for name, digest in listed.items():
                path = os.path.join(d, name)
                if not os.path.exists(path):
                    problems.append(("missing_artifact",
                                     f"{name} listed in SHA256SUMS, missing"))
                elif sha256_file(path) != digest:
                    cat = {"data.csv": "input_tampered",
                           "results.json": "result_tampered",
                           "config.json": "config_tampered",
                           "checkpoint.json": "checkpoint_tampered",
                           "claims.json": "claims_tampered"}.get(
                               name, "file_tampered")
                    problems.append((cat, f"{name} hash mismatch"))
    generic_claim_checks(d, recomputed["slope"], problems, steps)
    return rubric, problems, steps[0]


# ------------------------------------------------------------------ tampering
def tamper(kind, d):
    if kind == "alter_result":
        r = read_json(os.path.join(d, "results.json"))
        r["slope"] = r["slope"] * 2
        write_json(os.path.join(d, "results.json"), r)
    elif kind == "alter_input":
        xs, ys = load_csv(d)
        ys[0] += 5.0
        with open(os.path.join(d, "data.csv"), "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["x", "y"])
            w.writerows(zip(xs, ys))
    elif kind == "alter_config_seed":
        for name, key in (("provenance.json", None), ("config.json", "seed")):
            path = os.path.join(d, name)
            if os.path.exists(path):
                obj = read_json(path)
                if name == "provenance.json":
                    obj["source"]["seed"] = 12345
                else:
                    obj["seed"] = 12345
                write_json(path, obj)
    elif kind == "delete_results":
        os.remove(os.path.join(d, "results.json"))
    elif kind == "unsupported_citation":
        doc = read_json(os.path.join(d, "claims.json"))
        doc["claims"][0]["citations"].append(
            {"title": "Fabricated breakthrough", "doi": "10.9999/fake",
             "year": 2099})
        write_json(os.path.join(d, "claims.json"), doc)
    elif kind == "contradictory_claim":
        doc = read_json(os.path.join(d, "claims.json"))
        doc["claims"].append({"id": "c2", "text": "slope is negative",
                              "evidence_ids": ["e2"], "citations": []})
        doc["evidence"].append({"id": "e2", "claim_id": "c2",
                                "stance": "contradicts",
                                "text": "planted contradiction"})
        write_json(os.path.join(d, "claims.json"), doc)
    elif kind == "delete_data":
        os.remove(os.path.join(d, "data.csv"))
    elif kind == "corrupt_checkpoint":
        path = os.path.join(d, "checkpoint.json")
        obj = read_json(path)
        if "state" in obj:      # Sia checkpoint format
            obj["state"]["sum_xy"] += 100.0
        else:
            obj["sum_xy"] += 100.0
        write_json(path, obj)
    else:
        raise ValueError(kind)


# Cause categories that identify *what* was tampered (vs mere inconsistency).
CAUSE_CATEGORIES = {
    "alter_result": {"result_tampered"},
    "alter_input": {"input_tampered"},
    "alter_config_seed": {"config_tampered"},
    "delete_results": {"missing_artifact"},
    "unsupported_citation": {"unsupported_citation"},
    "contradictory_claim": {"contradictory_claim"},
    "delete_data": {"missing_data"},
    "corrupt_checkpoint": {"checkpoint_tampered"},
}
TAMPERS = list(CAUSE_CATEGORIES)


def main():
    bundles_root = os.path.join(HERE, "bundles")
    bundles, xs, ys, result = build_bundles(bundles_root)
    report = {"experiment": "OLS slope, y=1.5x+2+N(0,1), n=100",
              "seed": SEED, "true_slope": 1.5, "result": result,
              "rubric": RUBRIC, "arms": {}}
    for arm, d in bundles.items():
        rubric, problems, steps = audit(arm, d)
        times = []
        for _ in range(5):
            t0 = time.perf_counter()
            audit(arm, d)
            times.append(time.perf_counter() - t0)
        # Reproduction: Sia arm re-invokes the tool; conventional arms
        # actually execute their analyze.py in the bundle directory.
        bx, by = load_csv(d)
        t0 = time.perf_counter()
        if arm == "sia":
            repro = LAB.invoke("sia.stats.regression",
                               {"xs": bx, "ys": by})["result"]
        else:
            import subprocess
            proc = subprocess.run([sys.executable, "analyze.py"], cwd=d,
                                  capture_output=True, text=True, timeout=30)
            repro = json.loads(proc.stdout.strip().splitlines()[-1])
        repro_time = time.perf_counter() - t0
        # Checkpoint resume.
        ckpt = read_json(os.path.join(d, "checkpoint.json"))
        part = ckpt["state"] if arm == "sia" else ckpt
        t0 = time.perf_counter()
        resumed = finish_from_partial(
            {k: part[k] for k in ("upto", "n", "sum_x", "sum_y",
                                  "sum_xx", "sum_xy")}, bx, by)
        resume_time = time.perf_counter() - t0
        bundle_bytes = sum(os.path.getsize(os.path.join(d, f))
                           for f in os.listdir(d))
        tamper_results = {}
        for kind in TAMPERS:
            with tempfile.TemporaryDirectory() as tmp:
                copy_dir = os.path.join(tmp, arm)
                shutil.copytree(d, copy_dir)
                tamper(kind, copy_dir)
                _, probs, _ = audit(arm, copy_dir)
                cats = {c for c, _ in probs}
                tamper_results[kind] = {
                    "detected": bool(probs),
                    "cause_identified": bool(cats & CAUSE_CATEGORIES[kind]),
                    "problem_categories": sorted(cats),
                }
        report["arms"][arm] = {
            "rubric_score": sum(rubric.values()),
            "rubric_max": len(RUBRIC),
            "rubric": rubric,
            "clean_audit_problems": problems,
            "audit_time_median_s": round(statistics.median(times), 4),
            "audit_files_opened": steps,
            "bundle_bytes": bundle_bytes,
            "reproduction": {
                "success": abs(repro["slope"] - result["slope"]) < 1e-12,
                "time_s": round(repro_time, 6)},
            "checkpoint_resume": {
                "success": abs(resumed["slope"] - result["slope"]) < 1e-9,
                "time_s": round(resume_time, 6)},
            "tamper": tamper_results,
            "tamper_detected": sum(v["detected"]
                                   for v in tamper_results.values()),
            "tamper_cause_identified": sum(
                v["cause_identified"] for v in tamper_results.values()),
            "tamper_total": len(TAMPERS),
        }
        a = report["arms"][arm]
        print(arm, "rubric", a["rubric_score"], "/", a["rubric_max"],
              "detected", a["tamper_detected"], "/", a["tamper_total"],
              "cause", a["tamper_cause_identified"],
              "audit_s", a["audit_time_median_s"],
              "clean_problems", len(problems))
    with open(os.path.join(HERE, "results.json"), "w") as fh:
        json.dump(report, fh, indent=2, default=str)
    print("wrote", os.path.join(HERE, "results.json"))


if __name__ == "__main__":
    main()
