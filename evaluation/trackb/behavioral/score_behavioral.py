#!/usr/bin/env python3
"""Score Track B behavioral answers with evaluation.harness.score unchanged.

Verifies: references_sealed.json hash matches generation-time hash, and each
answers_*.json hash matches its lock file recorded before scoring.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "evaluation"))
import harness  # noqa: E402

REF_HASH_AT_GENERATION = \
    "45e763287ce0f93f736d780190b409df85538d917b8ee965649b79960b9f1f63"


def sha_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def ts(name):
    return int(open(os.path.join(HERE, name)).read().split()[-1])


def main():
    ref_path = os.path.join(HERE, "references_sealed.json")
    assert sha_file(ref_path) == REF_HASH_AT_GENERATION, "references changed!"
    references = json.load(open(ref_path))
    out = {"kind": "free_host_agent_behavioral_evaluation_NOT_paid_model",
           "agent": "free Muse agent, single agent, n=1 trial per task per "
                    "baseline, sequential A->B->C, isomorphic parameter "
                    "variants, designer==solver (not blinded; solver had "
                    "previously seen evaluation/tasks.json and harness.py)",
           "cost_usd": 0, "paid_models_used": False,
           "rubric": "evaluation.harness.score unchanged: total = "
                     "0.6*correctness + 0.2*claim_score + 0.2*reproducibility",
           "references_sha256": REF_HASH_AT_GENERATION,
           "baselines": {}}
    batch = {"A": ts("start_B.txt") - ts("start_A.txt"),
             "B": ts("start_C.txt") - ts("start_B.txt"),
             "C": ts("end_C.txt") - ts("start_C.txt")}
    labels = {"A": "A_no_sia_native_only",
              "B": "B_skills_prompts_only_toolkit_disabled",
              "C": "C_full_sia_toolkit_sdk"}
    for base in "ABC":
        ans_path = os.path.join(HERE, f"answers_{base}.json")
        lock = open(os.path.join(HERE, f"lock_{base}.txt")).read().split()[0]
        assert sha_file(ans_path) == lock, f"answers_{base} changed after lock"
        answers = json.load(open(ans_path))
        tasks = {t["id"]: t for t in
                 json.load(open(os.path.join(HERE, f"tasks_{base}.json")))["tasks"]}
        per = {}
        for tid, task in tasks.items():
            scored = harness.score(
                {"reference": references[base][tid],
                 "tolerance": task["tolerance"]}, answers[tid])
            per[tid] = scored
        totals = [v["total"] for v in per.values()]
        out["baselines"][labels[base]] = {
            "answers_sha256_locked": lock,
            "agent_batch_wall_clock_s_incl_code_writing": batch[base],
            "solve_script_wall_clock_s": answers["_meta"]["solve_wall_clock_s"],
            "mean_total": sum(totals) / len(totals),
            "tasks_within_tolerance": sum(v["within_tolerance"]
                                          for v in per.values()),
            "unsupported_claims_total": sum(v["unsupported_claims"]
                                            for v in per.values()),
            "tasks": per}
    canon = json.dumps(out, sort_keys=True, indent=2, default=str)
    with open(os.path.join(HERE, "behavioral_results.json"), "w") as f:
        f.write(canon + "\n")
    print("behavioral_results.json sha256",
          hashlib.sha256((canon + "\n").encode()).hexdigest())
    for name, b in out["baselines"].items():
        print(name, "mean_total", round(b["mean_total"], 4),
              "within_tol", b["tasks_within_tolerance"], "/8",
              "unsupported", b["unsupported_claims_total"],
              "batch_s", b["agent_batch_wall_clock_s_incl_code_writing"],
              "solve_s", round(b["solve_script_wall_clock_s"], 3))
        for tid, v in b["tasks"].items():
            print("  ", tid, "value", v["value"], "ref", v["reference"],
                  "err", v["abs_error"], "total", round(v["total"], 4))


if __name__ == "__main__":
    main()
