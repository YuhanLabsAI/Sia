#!/usr/bin/env python3
"""Deterministic scoring helpers for the Scientific Benchmark Suite.

Implements the pre-registered rubric arithmetic (BENCHMARK_PREREGISTRATION.md):
per-task rubric criteria scored 0/0.5/1 by a blinded human/LLM judge against
hidden/references.json, weighted by rubric weights; numeric answers checked
against hidden tolerances automatically where a numeric reference exists.
This module does NOT judge free text and must not be presented as doing so.
"""
from __future__ import annotations

import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def load_suite():
    with open(os.path.join(HERE, "tasks.json")) as fh:
        tasks = {t["task_id"]: t for t in json.load(fh)["tasks"]}
    with open(os.path.join(HERE, "hidden", "references.json")) as fh:
        refs = json.load(fh)["references"]
    return tasks, refs


def numeric_score(task_id, submitted: dict, refs=None):
    """Fraction of hidden numeric values matched within tolerance.
    Returns None when the task has no numeric reference (judge-scored)."""
    if refs is None:
        _, refs = load_suite()
    ref = refs[task_id]["reference"]
    values = ref.get("values", {})
    tols = ref.get("tolerances", {})
    numeric = {k: v for k, v in values.items()
               if isinstance(v, (int, float))}
    if not numeric:
        return None
    hits = 0
    for key, expected in numeric.items():
        got = submitted.get(key)
        tol = tols.get(key, tols.get("values", 1e-6))
        if isinstance(got, (int, float)) and abs(got - expected) <= \
                tol * max(1.0, abs(expected)) if tol < 0.01 else \
                isinstance(got, (int, float)) and abs(got - expected) <= tol:
            hits += 1
    return hits / len(numeric)


def rubric_score(task_id, criterion_scores, refs=None):
    """criterion_scores: list of 0/0.5/1 aligned with hidden rubric.
    Returns weighted score in [0,1]. Missing criteria score 0 (kept)."""
    if refs is None:
        _, refs = load_suite()
    rubric = refs[task_id]["rubric"]
    if len(criterion_scores) != len(rubric):
        raise ValueError(f"{task_id}: expected {len(rubric)} criterion "
                         f"scores, got {len(criterion_scores)}")
    if any(s not in (0, 0.5, 1) for s in criterion_scores):
        raise ValueError("criterion scores must be 0, 0.5 or 1")
    total_w = sum(r["weight"] for r in rubric)
    return sum(r["weight"] * s for r, s in zip(rubric, criterion_scores)) \
        / total_w


def aggregate(per_task_scores):
    """Mean score with a task-cluster bootstrap-free normal CI reported
    alongside n; preregistration requires cluster-aware CIs for agent
    comparisons - this is the descriptive summary only."""
    vals = list(per_task_scores.values())
    n = len(vals)
    mean = sum(vals) / n
    if n > 1:
        var = sum((v - mean) ** 2 for v in vals) / (n - 1)
        se = math.sqrt(var / n)
    else:
        se = float("nan")
    return {"n_tasks": n, "mean": mean, "se_tasks": se,
            "ci95_normal": [mean - 1.96 * se, mean + 1.96 * se]}


if __name__ == "__main__":
    tasks, refs = load_suite()
    print(f"{len(tasks)} tasks, {len(refs)} hidden references")
    # self-test: perfect rubric scores give 1.0, zeros give 0.0
    for tid in tasks:
        k = len(refs[tid]["rubric"])
        assert rubric_score(tid, [1] * k, refs) == 1.0
        assert rubric_score(tid, [0] * k, refs) == 0.0
    print("scoring self-test passed (rubric arithmetic only; "
          "no agent was scored)")
