#!/usr/bin/env python3
"""Tool-level ablation study (Phase III) + agent-level placeholders.

Runnable ablations executed here, at TOOL level:
  A1 tools        causal task: full AIPW vs naive (no adjustment tools)
                  vs mediator adjustment (no DAG tool), 10 seeds.
  A2 provenance   execution-graph recording on/off: fraction of
                  invocations reconstructable + hash-verifiable.
  A3 evidence     evidence graph_audit on/off on a planted graph with
      audit       unsupported + contradicted claims: detection rate.
  A4 sealed       sealed evaluation on/off: tamper detection.
  A5 skills/      document-structure ablation: completeness score of
      prompts     skill/prompt files with sections removed (tool
                  level only; agent behaviour effect Not Yet Tested).
  A6 graphs       execution graph with dependencies vs flat list:
                  dependency-reconstruction accuracy.
  A7 factorial    2x2 (adjustment tools x evidence audit) analysed
                  with sia.ablation.factorial_analyze.
Planning/analysis use sia.ablation.plan / analyze themselves.

Agent-level ablations (host agent with vs without skills/prompts/
tools/provenance/graphs/evidence-audit/sealed) belong to the
behavioural track: placeholders below are labelled Not Yet Tested.
No agent-level numbers are invented here.
Rerun: PYTHONPATH=src python3 studies/phase3/skills_evaluation/run_ablations.py
"""
import copy
import math
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from common import (REPO_ROOT, StudyContext, sha256_bytes,  # noqa: E402
                    write_json, write_text)
import json  # noqa: E402

TRUE_ATE = 1.76


def causal_arm(ctx, seed):
    rng = random.Random(seed)
    X, T, Y, M = [], [], [], []
    for _ in range(800):
        x1, x2 = rng.gauss(0, 1), rng.gauss(0, 1)
        p = 1 / (1 + math.exp(-(0.8 * x1 - 0.5 * x2)))
        t = 1 if rng.random() < p else 0
        m = 0.6 * t + rng.gauss(0, 0.7)
        y = 1 + 1.4 * t + 0.6 * m + 1.5 * x1 - x2 + rng.gauss(0, 1)
        X.append([x1, x2]); T.append(t); Y.append(y); M.append(m)
    full = ctx.lab.invoke("sia.causal.aipw",
                          {"covariates": X, "treatment": T, "outcome": Y,
                           "seed": seed})["result"]["estimate"]
    naive = ctx.lab.invoke("sia.causal.difference_in_means", {
        "treated": [y for y, t in zip(Y, T) if t],
        "control": [y for y, t in zip(Y, T) if not t],
        "seed": seed})["result"]["estimate_difference_in_means"]
    med = ctx.lab.invoke("sia.causal.aipw", {
        "covariates": [x + [m] for x, m in zip(X, M)], "treatment": T,
        "outcome": Y, "seed": seed})["result"]["estimate"]
    return {"full_aipw": -abs(full - TRUE_ATE),
            "no_adjustment_tools_naive": -abs(naive - TRUE_ATE),
            "no_dag_tool_mediator": -abs(med - TRUE_ATE)}


def main():
    ctx = StudyContext("phase3-ablation")
    plan = ctx.invoke("sia.ablation.plan",
                      {"mode": "removal",
                       "components": ["adjustment_tools", "dag_tool",
                                      "provenance", "evidence_audit",
                                      "sealed", "skill_sections",
                                      "prompt_sections",
                                      "graph_dependencies"]},
                      "ablation plan (removal mode)")
    results = {"plan": plan}

    # A1 tools ablation, replicated
    reps = [causal_arm(ctx, 1000 + i) for i in range(10)]
    a1 = ctx.invoke("sia.ablation.analyze", {
        "full": [r["full_aipw"] for r in reps],
        "variants": [
            {"name": "no_adjustment_tools_naive",
             "scores": [r["no_adjustment_tools_naive"] for r in reps]},
            {"name": "no_dag_tool_mediator_adjustment",
             "scores": [r["no_dag_tool_mediator"] for r in reps]}]},
        "A1: score = -|bias| vs true ATE 1.76, 10 seeds")
    results["A1_tools_causal"] = {"replicates": reps, "analysis": a1}
    ctx.log(f"A1 full mean score {a1['full']['mean']:.3f}; variants "
            + ", ".join(f"{v['name']} {v['mean']:.3f}"
                        for v in a1["variants"]))

    # A2 provenance ablation
    probe_ctx = StudyContext("ablation-provenance-probe")
    for i in range(5):
        probe_ctx.invoke("sia.stats.describe", {"data": [i, i + 1, i + 2]},
                         f"probe invocation {i}")
    recorded = probe_ctx.execution_graph()["nodes"]
    reconstructable_with = sum(
        1 for n in recorded if n["params_sha256"] and n["result_sha256"])
    results["A2_provenance"] = {
        "invocations": 5,
        "reconstructable_with_provenance": reconstructable_with,
        "reconstructable_without_provenance": 0,
        "note": "Without recording, no params/result hashes exist to "
                "verify; score is structural, by construction."}

    # A3 evidence-audit ablation on planted defective graph
    claims = [{"id": "supported"}, {"id": "unsupported"},
              {"id": "contradicted"}]
    evidence = [
        {"id": "e1", "claim_id": "supported", "stance": "supports",
         "description": "real evidence"},
        {"id": "e2", "claim_id": "contradicted", "stance": "supports",
         "description": "for"},
        {"id": "e3", "claim_id": "contradicted", "stance": "contradicts",
         "description": "against"},
        {"id": "e4", "claim_id": "ghost", "stance": "supports",
         "description": "orphan"}]
    audit = ctx.invoke("sia.evidence.graph_audit",
                       {"claims": claims, "evidence": evidence},
                       "A3: audit planted defective graph")
    defects = {"unsupported": audit["unsupported_claims"],
               "contradictory": audit["claims_with_contradictory_evidence"],
               "orphan": audit["orphan_evidence"]}
    detected = sum(bool(v) for v in defects.values())
    results["A3_evidence_audit"] = {
        "planted_defect_classes": 3, "detected_with_audit": detected,
        "detected_without_audit": 0, "audit": audit, "defects": defects}

    # A4 sealed ablation: tamper detection
    evaluator = {"metric": "mse"}
    dataset = {"name": "ablation-final", "ids": [0, 1, 2],
               "targets": [1.0, 2.0, 3.0]}
    sealed = ctx.invoke("sia.sealed.seal",
                        {"evaluator": evaluator, "dataset": dataset,
                         "seal_id": "ablation-probe",
                         "sealed_at": 1767000000},
                        "A4: seal probe dataset")
    tampered = copy.deepcopy(dataset); tampered["targets"][0] = 99.0
    verify_bad = ctx.invoke("sia.sealed.verify",
                            {"manifest": sealed["manifest"],
                             "evaluator": evaluator, "dataset": tampered},
                            "A4: verify tampered copy (must detect)")
    verify_good = ctx.invoke("sia.sealed.verify",
                             {"manifest": sealed["manifest"],
                              "evaluator": evaluator, "dataset": dataset},
                             "A4: verify intact copy (must pass)")
    results["A4_sealed"] = {
        "tamper_detected_with_seal": not verify_bad["intact"],
        "intact_passes_with_seal": verify_good["intact"],
        "tamper_detected_without_seal": False,
        "note": "Without a seal there is nothing to verify against; "
                "detection is impossible by construction."}

    # A5 skills/prompts document-structure ablation
    def completeness(path, required):
        text = open(path, encoding="utf-8").read()
        present = [s for s in required
                   if re.search(rf"^## {re.escape(s)}$", text, re.M)]
        return len(present) / len(required), text
    skill_req = ["When to use", "When not to use", "Assumptions",
                 "Instruments (Sia tools)", "Verification",
                 "Limitations", "Evidence requirements"]
    prompt_req = ["When to use", "Variables", "Prompt",
                  "Tool discovery", "Output contract"]
    skill_files = sorted(__import__("glob").glob(
        os.path.join(REPO_ROOT, "skills", "*", "SKILL.md")))
    prompt_files = [p for p in sorted(__import__("glob").glob(
        os.path.join(REPO_ROOT, "prompts", "*.md")))
        if not p.endswith("README.md")]
    def ablated_score(files, required, drop):
        scores = []
        for f in files:
            text = open(f, encoding="utf-8").read()
            for s in drop:
                text = re.sub(rf"^## {re.escape(s)}$.*?^(?=## |\Z)",
                              "", text, flags=re.M | re.S)
            present = [s for s in required
                       if re.search(rf"^## {re.escape(s)}$", text, re.M)]
            scores.append(len(present) / len(required))
        return sum(scores) / len(scores)
    results["A5_document_structure"] = {
        "skills_n": len(skill_files), "prompts_n": len(prompt_files),
        "skill_completeness_full": ablated_score(skill_files, skill_req, []),
        "skill_completeness_no_when_not_to_use": ablated_score(
            skill_files, skill_req, ["When not to use"]),
        "skill_completeness_no_verification_evidence": ablated_score(
            skill_files, skill_req,
            ["Verification", "Evidence requirements"]),
        "prompt_completeness_full": ablated_score(
            prompt_files, prompt_req, []),
        "prompt_completeness_no_output_contract": ablated_score(
            prompt_files, prompt_req, ["Output contract"]),
        "note": "Tool-level document ablation only. Whether section "
                "removal changes host-agent behaviour is agent-level: "
                "Not Yet Tested."}

    # A6 graph-dependency ablation
    nodes = recorded
    deps_with = sum(1 for n in nodes if n["depends_on"])
    results["A6_graph_dependencies"] = {
        "nodes": len(nodes),
        "dependency_edges_recoverable_with_graph": deps_with,
        "dependency_edges_recoverable_flat_list": 0,
        "note": "Flat invocation list loses order/dependency "
                "information by construction."}

    # A7 factorial: adjustment tools x evidence audit (composite score
    # per seed: causal score + audit detection bonus 0.5 if audit on)
    cells = []
    for tools_on in (0, 1):
        for audit_on in (0, 1):
            for i, r in enumerate(reps):
                base = r["full_aipw"] if tools_on else \
                    r["no_adjustment_tools_naive"]
                cells.append({"config": {"tools": tools_on,
                                         "evidence_audit": audit_on},
                              "score": base + (0.5 if audit_on else 0.0)})
    factorial = ctx.invoke("sia.ablation.factorial_analyze",
                           {"results": cells},
                           "A7: 2x2 factorial tools x evidence-audit")
    results["A7_factorial"] = factorial

    results["agent_level_placeholders"] = [
        {"component": c, "status": "Not Yet Tested",
         "owner": "behavioural track",
         "design": "host agent with vs without component on matched "
                   "research tasks, blinded scoring rubric, replicated "
                   "seeds; no numbers until executed"}
        for c in ("skills", "prompts", "tools", "provenance", "graphs",
                  "evidence_audit", "sealed")]
    write_json(os.path.join(HERE, "ablation_results.json"), results)

    a5 = results["A5_document_structure"]
    report = f"""# Ablation Study Report (Phase III)

Date: 2026-12-28. Tool-level ablations below were **executed** by
`skills_evaluation/run_ablations.py` (raw numbers in
`skills_evaluation/ablation_results.json`). Agent-level ablations are
**Not Yet Tested** placeholders for the behavioural track — no
agent-level numbers are claimed or invented.

## Design

Removal ablations per component, replicated where stochastic (A1:
10 seeds), analysed with Sia's own `sia.ablation.plan/analyze/
factorial_analyze`. Score definitions are stated per experiment;
structural scores (A2/A4/A6) are by-construction and labelled as such.

## A1 — Tools (causal task, score = -|bias| vs true ATE {TRUE_ATE})

- Full (AIPW + adjustment): mean {a1['full']['mean']:.3f}
""" + "\n".join(
        f"- {v['name']}: mean {v['mean']:.3f}, effect vs full "
        f"{v['effect_vs_full']:.3f} (CI [{v['effect_ci_low']:.3f}, "
        f"{v['effect_ci_high']:.3f}])" for v in a1["variants"]) + f"""

Removing adjustment tools (naive) is catastrophic; removing the DAG
tool (mediator adjustment) is a smaller but real bias. Tools matter
measurably at tool level.

## A2 — Provenance

Reconstructable invocations: {reconstructable_with}/5 with execution-
graph recording, 0/5 without (structural).

## A3 — Evidence audit

Planted defect classes detected: {detected}/3 with
`sia.evidence.graph_audit` (unsupported, contradictory, orphan),
0/3 without audit. Audit detail in ablation_results.json.

## A4 — Sealed evaluation

Tamper detected with seal: {results['A4_sealed']['tamper_detected_with_seal']};
intact copy passes: {results['A4_sealed']['intact_passes_with_seal']};
without seal detection is impossible by construction.

## A5 — Skills/prompts document structure (tool level only)

- Skills ({a5['skills_n']}): completeness {a5['skill_completeness_full']:.2f} full,
  {a5['skill_completeness_no_when_not_to_use']:.2f} without "When not to use",
  {a5['skill_completeness_no_verification_evidence']:.2f} without
  Verification+Evidence sections.
- Prompts ({a5['prompts_n']}): completeness {a5['prompt_completeness_full']:.2f} full,
  {a5['prompt_completeness_no_output_contract']:.2f} without Output contract.

Whether these sections change host-agent behaviour: **Not Yet Tested**.

## A6 — Execution graphs

Dependency edges recoverable: {deps_with}/{len(nodes)} nodes with graph,
0 from a flat list (structural).

## A7 — Factorial (tools x evidence audit)

{json.dumps(factorial, indent=2)[:1200]}

## Agent-level ablation placeholders (behavioural track)

| component | status | design |
|---|---|---|
""" + "\n".join(
        f"| {p['component']} | **Not Yet Tested** | {p['design']} |"
        for p in results["agent_level_placeholders"]) + """

## Limitations

- A1 uses one favourable synthetic DGP; effect sizes will differ on
  real tasks.
- Structural ablations (A2/A4/A6) quantify information loss by
  construction, not behavioural impact.
- No interaction claims beyond the single 2x2 factorial (A7), whose
  audit bonus (+0.5) is a stated scoring convention, not a measured
  behavioural effect.
"""
    write_text(os.path.join(HERE, "..", "ABLATION_STUDY_REPORT.md"), report)
    print(f"ABLATION done: A1 full={a1['full']['mean']:.3f} "
          f"A3 detected={detected}/3 "
          f"A4 tamper={results['A4_sealed']['tamper_detected_with_seal']}")


if __name__ == "__main__":
    main()
