#!/usr/bin/env python3
"""Scoring arithmetic for benchmark v2: rubric weights + numeric tolerances.
Does not judge free text; judges supply criterion scores 0/0.5/1."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))

def load_refs():
    return json.load(open(os.path.join(HERE, "hidden", "references.json")))["references"]

def numeric_score(task_id, answers, refs=None):
    """answers: {name: value}. Returns (fraction within tol, detail)."""
    refs = refs or load_refs()
    spec = refs[task_id]["numeric"]
    if not spec:
        return None, {}
    detail = {}
    for name, (ref, tol) in spec.items():
        got = answers.get(name)
        detail[name] = bool(got is not None and abs(got - ref) <= tol)
    return sum(detail.values()) / len(detail), detail

def rubric_score(task_id, criterion_scores, refs=None):
    refs = refs or load_refs()
    rub = refs[task_id]["rubric"]
    assert len(criterion_scores) == len(rub), (task_id, len(criterion_scores), len(rub))
    assert all(s in (0, 0.5, 1) for s in criterion_scores)
    return sum(s * w for s, (_, w) in zip(criterion_scores, rub)) / sum(w for _, w in rub)

if __name__ == "__main__":
    refs = load_refs()
    print(f"{len(refs)} tasks, {sum(len(r['numeric']) for r in refs.values())} numeric refs, "
          f"{sum(len(r['rubric']) for r in refs.values())} rubric criteria")
