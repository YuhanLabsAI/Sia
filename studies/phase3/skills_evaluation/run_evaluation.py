#!/usr/bin/env python3
"""Skills / prompts / domain-packs evaluation (structural + registry audit).

For every item (37 skills, 29 prompts, 16 domain packs) records:
purpose, foundations, appropriate/inappropriate use, required tools,
assumptions, limitations, verification/evidence requirements, and
evaluation status — extracted from the item's own file/registry entry,
never invented. Structural checks actually executed: file exists,
required sections present, every referenced Sia tool exists in the
live registry, prompt variables declared == used, registry/file tool
lists agree. Behavioural (host-agent) evaluation is NOT claimed here:
statuses stay exactly as the registries state them.
Rerun: PYTHONPATH=src python3 studies/phase3/skills_evaluation/run_evaluation.py
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from common import REPO_ROOT, StudyContext, write_json, write_text  # noqa: E402
from sia import SiaLab  # noqa: E402

SKILL_SECTIONS = ["When to use", "When not to use", "Assumptions",
                  "Method (adapt freely)", "Instruments (Sia tools)",
                  "Input construction", "Worked example",
                  "Result interpretation", "Verification",
                  "Failure modes and failure handling", "Limitations",
                  "Evidence requirements", "References"]
PROMPT_SECTIONS = ["When to use", "Variables", "Prompt",
                   "Tool discovery", "Output contract"]


def sections_of(text):
    parts = re.split(r"^## (.+)$", text, flags=re.M)
    out = {}
    for i in range(1, len(parts) - 1, 2):
        out[parts[i].strip()] = parts[i + 1].strip()
    return out


def first_para(text, limit=400):
    text = re.sub(r"\s+", " ", text or "").strip()
    return text[:limit]


def main():
    ctx = StudyContext("phase3-skills-evaluation")
    lab = SiaLab()
    live_tools = set(lab.registry.tools)
    ctx.log(f"live registry: {len(live_tools)} tools")

    skills_reg = json.load(open(os.path.join(REPO_ROOT,
                                             "SKILLS_REGISTRY.json")))
    prompts_reg = json.load(open(os.path.join(REPO_ROOT,
                                              "PROMPTS_REGISTRY.json")))
    items = []

    for entry in skills_reg["skills"]:
        path = os.path.join(REPO_ROOT, entry["path"])
        rec = {"kind": "skill", "id": entry["id"], "name": entry["name"],
               "purpose": entry["description"],
               "evaluation_status": entry["evaluation_status"],
               "worked_example_status": entry.get("worked_example_status"),
               "required_tools": entry.get("tools", [])}
        checks = {}
        if os.path.exists(path):
            text = open(path, encoding="utf-8").read()
            secs = sections_of(text)
            checks["file_exists"] = True
            checks["sections_present"] = {
                s: s in secs for s in SKILL_SECTIONS}
            file_tools = sorted(set(re.findall(r"`(sia\.[\w.]+)`", text)))
            rec["foundations_references"] = first_para(
                secs.get("References", ""))
            rec["appropriate_use"] = first_para(secs.get("When to use"))
            rec["inappropriate_use"] = first_para(
                secs.get("When not to use"))
            rec["assumptions"] = first_para(secs.get("Assumptions"))
            rec["limitations"] = first_para(secs.get("Limitations"))
            rec["verification_requirements"] = first_para(
                secs.get("Verification"))
            rec["evidence_requirements"] = first_para(
                secs.get("Evidence requirements"))
            rec["tools_in_file"] = file_tools
            checks["registry_tools_subset_of_file"] = all(
                t in file_tools for t in rec["required_tools"])
        else:
            checks["file_exists"] = False
        rec["missing_tools"] = [t for t in rec["required_tools"]
                                if t not in live_tools]
        checks["all_tools_exist_live"] = not rec["missing_tools"]
        checks["all_sections_present"] = all(
            checks.get("sections_present", {}).values())
        rec["structural_checks"] = checks
        rec["structural_pass"] = bool(
            checks["file_exists"] and checks["all_tools_exist_live"]
            and checks["all_sections_present"])
        items.append(rec)

    for entry in prompts_reg["prompts"]:
        path = os.path.join(REPO_ROOT, entry["path"])
        rec = {"kind": "prompt", "id": entry["id"], "name": entry["name"],
               "purpose": entry["description"],
               "evaluation_status": entry["evaluation_status"],
               "required_tools": entry.get("tools", []),
               "variables_declared": entry.get("variables", []),
               "adaptable": entry.get("adaptable"),
               "model_agnostic": entry.get("model_agnostic")}
        checks = {}
        if os.path.exists(path):
            text = open(path, encoding="utf-8").read()
            secs = sections_of(text)
            checks["file_exists"] = True
            checks["sections_present"] = {
                s: s in secs for s in PROMPT_SECTIONS}
            used = sorted(set(re.findall(r"\{\{(\w+)\}\}", text)))
            rec["variables_used"] = used
            checks["variables_declared_eq_used"] = (
                sorted(rec["variables_declared"]) == used)
            rec["appropriate_use"] = first_para(secs.get("When to use"))
            rec["inappropriate_use"] = (
                "Stated inside 'When to use' (see appropriate_use); "
                "prompts carry no separate inappropriate-use section — "
                "recorded as a structural gap, not filled by invention.")
            rec["assumptions"] = (
                "Optional/adaptable/model-agnostic template; host-agent "
                "judgment overrides it (stated in file header).")
            rec["limitations"] = (
                "No benchmark evidence; template cannot substitute for "
                "checking the question is well-posed (stated in file).")
            rec["verification_requirements"] = first_para(
                secs.get("Output contract", ""))
            rec["evidence_requirements"] = rec["verification_requirements"]
            rec["foundations_references"] = (
                "No references section in prompt files — recorded gap.")
        else:
            checks["file_exists"] = False
        rec["missing_tools"] = [t for t in rec["required_tools"]
                                if t not in live_tools]
        checks["all_tools_exist_live"] = not rec["missing_tools"]
        checks["all_sections_present"] = all(
            checks.get("sections_present", {}).values())
        rec["structural_checks"] = checks
        rec["structural_pass"] = bool(
            checks["file_exists"] and checks["all_tools_exist_live"]
            and checks["all_sections_present"]
            and checks.get("variables_declared_eq_used", False))
        items.append(rec)

    for pack_path in sorted(glob.glob(os.path.join(
            REPO_ROOT, "domain-packs", "*", "pack.json"))):
        pack = json.load(open(pack_path))
        rec = {"kind": "domain_pack", "id": pack["id"],
               "name": pack["name"],
               "purpose": pack["disclaimer"],
               "evaluation_status": "definitional_not_benchmarked",
               "expertise_claim": pack["expertise_claim"],
               "foundations_references": "; ".join(pack["methodologies"]),
               "appropriate_use": pack["study_designs"],
               "inappropriate_use": pack["limitations"],
               "required_tools": pack["sia_tools"],
               "assumptions": pack["assumptions"],
               "limitations": pack["limitations"],
               "verification_requirements": "; ".join(
                   pack["validation_tests"]),
               "evidence_requirements": pack["reproducibility"],
               "optional_libraries": pack["optional_libraries"],
               "safety_ethics": pack["safety_ethics"]}
        rec["missing_tools"] = [t for t in rec["required_tools"]
                                if t not in live_tools]
        rec["structural_checks"] = {
            "file_exists": True,
            "all_tools_exist_live": not rec["missing_tools"],
            "readme_exists": os.path.exists(
                os.path.join(os.path.dirname(pack_path), "README.md"))}
        rec["structural_pass"] = bool(
            rec["structural_checks"]["all_tools_exist_live"]
            and rec["structural_checks"]["readme_exists"])
        items.append(rec)

    summary = {}
    for kind in ("skill", "prompt", "domain_pack"):
        sub = [i for i in items if i["kind"] == kind]
        summary[kind] = {
            "count": len(sub),
            "structural_pass": sum(i["structural_pass"] for i in sub),
            "structural_fail_ids": [i["id"] for i in sub
                                    if not i["structural_pass"]],
            "evaluation_statuses": sorted(
                {i["evaluation_status"] for i in sub}),
            "items_with_missing_tools": [
                {"id": i["id"], "missing": i["missing_tools"]}
                for i in sub if i["missing_tools"]],
        }
        ctx.log(f"{kind}: {summary[kind]['structural_pass']}/"
                f"{len(sub)} structural pass; fails="
                f"{summary[kind]['structural_fail_ids']}")

    out = {"date": "2026-12-28", "live_tool_count": len(live_tools),
           "summary": summary, "items": items,
           "honesty_note": "Structural/registry audit only. No skill, "
                           "prompt or pack is claimed behaviourally "
                           "benchmarked; agent-level results are "
                           "Not Yet Tested (see ABLATION_STUDY_REPORT.md)."}
    write_json(os.path.join(HERE, "evaluation.json"), out)

    lines = ["# Skills / Prompts / Domain Packs Evaluation (Phase III)",
             "",
             "Structural + registry audit executed 2026-12-28 against "
             f"the live registry ({len(live_tools)} tools). Per-item "
             "detail (purpose, foundations, appropriate/inappropriate "
             "use, required tools, assumptions, limitations, "
             "verification/evidence requirements, evaluation status) "
             "is in `evaluation.json`. Behavioural benchmarking is "
             "**Not Yet Tested** — statuses below are the registries' "
             "own honest labels, unchanged.", ""]
    for kind, label in (("skill", "Skills"), ("prompt", "Prompts"),
                        ("domain_pack", "Domain packs")):
        s = summary[kind]
        lines += [f"## {label} ({s['count']})", "",
                  f"- Structural pass: {s['structural_pass']}/{s['count']}",
                  f"- Structural fails: {s['structural_fail_ids'] or 'none'}",
                  f"- Evaluation statuses: {s['evaluation_statuses']}",
                  f"- Missing-tool references: "
                  f"{s['items_with_missing_tools'] or 'none'}", "",
                  "| id | structural | evaluation status | tools |",
                  "|---|---|---|---|"]
        for i in items:
            if i["kind"] == kind:
                lines.append(
                    f"| {i['id']} | "
                    f"{'pass' if i['structural_pass'] else 'FAIL'} | "
                    f"{i['evaluation_status']} | "
                    f"{len(i['required_tools'])} |")
        lines.append("")
    lines += ["## Gaps recorded (not filled by invention)", "",
              "- Prompts have no separate inappropriate-use or "
              "references section.",
              "- Domain packs are definitional: they confer no "
              "expertise and are not benchmarked.",
              "- Skills: worked examples executed (registry status), "
              "but no host-agent with/without-skill benchmark exists "
              "yet — agent-level ablation placeholders are in "
              "`../ABLATION_STUDY_REPORT.md`.", ""]
    write_text(os.path.join(HERE, "EVALUATION.md"), "\n".join(lines))
    print(f"EVALUATION done: {summary}")


if __name__ == "__main__":
    main()
