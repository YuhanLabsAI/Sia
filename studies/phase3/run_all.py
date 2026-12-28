#!/usr/bin/env python3
"""Run the whole Phase III track: 8 studies + evaluation + ablations
+ package validation, then regenerate CROSS_DOMAIN_STUDIES_REPORT.md
from the executed results (never hand-written numbers).

Usage: PYTHONPATH=src python3 studies/phase3/run_all.py [--summary-only]
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIES = ["01_meta_analysis", "02_causal_inference",
           "03_time_series_forecasting", "04_symbolic_discovery",
           "05_algorithm_optimization", "06_scientific_ml",
           "07_global_sensitivity", "08_systematic_literature_review"]


def run(script):
    print(f"== {script}")
    r = subprocess.run([sys.executable, script], cwd=os.path.join(HERE, "..", ".."))
    if r.returncode != 0:
        print(f"FAILED: {script} (exit {r.returncode})")
        return False
    return True


def headline(study):
    meta = json.load(open(os.path.join(HERE, study, "study_meta.json")))
    res = json.load(open(os.path.join(HERE, study, "results.json")))
    graph = json.load(open(os.path.join(HERE, study,
                                        "execution_graph.json")))
    return meta, res, graph


def summary():
    lines = ["# Cross-Domain Studies Report (Phase III)", "",
             "Eight end-to-end studies executed 2026-12-28 by the host "
             "agent (scientist) using Sia instruments (laboratory). "
             "Tools were chosen freely per study — no mandatory "
             "pipeline. No internal LLM; zero paid services. Real "
             "published data where available (Study 01; Study 08 "
             "frozen real search corpus, pilot-bounded); synthetic "
             "data elsewhere is clearly labelled with known ground "
             "truth. Negative results are kept in every package. "
             "This summary is generated from executed `results.json` "
             "files by `run_all.py`.", "",
             "| # | study | data | tools executed | failed probes | "
             "headline |", "|---|---|---|---|---|---|"]
    details = []
    for s in STUDIES:
        meta, res, graph = headline(s)
        head = res.get("headline", {})
        head_txt = "; ".join(f"{k}={v}" for k, v in list(head.items())[:4]) \
            if isinstance(head, dict) else str(head)
        lines.append(
            f"| {s[:2]} | [{meta['title']}]({s}/REPORT.md) | "
            f"{meta['data_provenance'].split(':')[0]} | "
            f"{graph['tool_count']} | {graph['failed_count']} | "
            f"{head_txt[:180]} |")
        details += [f"## {s} — {meta['domain']}", "",
                    f"- Question: {meta['question']}",
                    f"- Data: {meta['data_provenance']}",
                    f"- Headline: `{json.dumps(head, default=str)[:600]}`",
                    f"- Negative results: "
                    f"{len(res.get('negative_results', []))} recorded "
                    f"(see {s}/REPORT.md)",
                    f"- Limitations: {'; '.join(meta['limitations'])}",
                    f"- Package: `{s}/` (REPORT.md, config.json, "
                    "results.json, evidence.json, execution_graph.json, "
                    "figures/, tables/, reproducibility/)",
                    f"- Rerun: `PYTHONPATH=src python3 "
                    f"studies/phase3/{s}/run_study.py`", ""]
    lines += ["", "## Blocked / bounded items (labelled, not hidden)", "",
              "- Study 08 is a **pilot** systematic review: definitive "
              "SLR is BLOCKED on bibliographic-database access, full "
              "texts and dual screening.",
              "- REML meta-analysis pooling, seasonal (Holt-Winters/"
              "SARIMA) forecasting, and non-linear ML models are not "
              "implemented in Sia; studies 01/03/06 quantify around "
              "those gaps and record failed probes.",
              "- Commit SHA is a placeholder in every package: this "
              "checkout has no local .git directory.",
              "- Agent-level skill/prompt ablation: **Not Yet Tested** "
              "(behavioural track; see ABLATION_STUDY_REPORT.md).",
              "", "## Companion reports", "",
              "- `ABLATION_STUDY_REPORT.md` — tool-level ablations "
              "executed; agent-level placeholders.",
              "- `REPRODUCIBILITY_GUIDE.md` — package format, "
              "exporters, validation, rerun commands.",
              "- `skills_evaluation/EVALUATION.md` — 37 skills / 29 "
              "prompts / 16 domain packs structural audit.", ""]
    lines += details
    path = os.path.join(HERE, "CROSS_DOMAIN_STUDIES_REPORT.md")
    open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"wrote {path}")


def main():
    if "--summary-only" not in sys.argv:
        ok = True
        for s in STUDIES:
            ok = run(os.path.join(HERE, s, "run_study.py")) and ok
        ok = run(os.path.join(HERE, "skills_evaluation",
                              "run_evaluation.py")) and ok
        ok = run(os.path.join(HERE, "skills_evaluation",
                              "run_ablations.py")) and ok
        ok = run(os.path.join(HERE, "reproducibility",
                              "validate_packages.py")) and ok
        if not ok:
            sys.exit(1)
    summary()


if __name__ == "__main__":
    main()
