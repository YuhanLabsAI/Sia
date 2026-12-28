"""Phase II Track C instruments: research-task contracts, evaluators, sealed
evaluation, discovery/investigation, ablation/replication, evidence audit,
post-hoc analysis, campaign management and a run inspector.

These adapt prior-autonomous-system-style mechanisms (task drafting, rubric/evaluator,
investigation loops, sealed final evaluation, ablations, post-hoc analysis,
campaigns, inspector) as *agent-controlled instruments*. Nothing here is an
autonomous pipeline and there is no internal LLM: the host agent supplies the
hypotheses, candidates, scores and decisions; these tools only validate,
hash, bookkeep and compute.

State handling: stateless params-in / results-out. Registries, logs and
campaigns are explicit JSON-able state objects passed in and returned updated
(deep-copied, never mutated in place), so tools compose freely and the host
agent decides where state lives. The only exceptions are the campaign
checkpoint and the inspector HTML report, which write a file *only* when a
workspace is attached to the context and saving was requested; otherwise the
state / HTML is returned in the result.

Reuse: hypothesis registry, evidence store and TF-IDF live in
``sia.research``; factorial designs in ``sia.experiments``; the DAG in
``sia.orchestrator`` (campaign manifests are validated as execution graphs);
workspace provenance in ``sia.workspace``. This module extends, not duplicates.
"""
from __future__ import annotations

import copy
import difflib
import hashlib
import html as _html
import itertools
import json
import math
import os
import random
import re
import statistics
import time
from collections import Counter, defaultdict

from .errors import ValidationError
from . import numerics as _numlib
from .registry import EngineSpec

# --------------------------------------------------------------------------
# small numeric / validation helpers
# --------------------------------------------------------------------------

def _hash(obj):
    """Canonical-JSON SHA-256 of a JSON-able object."""
    blob = json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      default=str).encode()
    return hashlib.sha256(blob).hexdigest()


def _req(params, key):
    if key not in params or params[key] is None:
        raise ValidationError(f"missing required parameter '{key}'")
    return params[key]


def _num(x, what="value"):
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise ValidationError(f"{what} must be a number, got {type(x).__name__}")
    x = float(x)
    if not math.isfinite(x):
        raise ValidationError(f"{what} must be finite")
    return x


def _nums(xs, what="values", min_len=1):
    if not isinstance(xs, list) or len(xs) < min_len:
        raise ValidationError(f"{what} must be a list of >= {min_len} numbers")
    return [_num(x, f"{what}[{i}]") for i, x in enumerate(xs)]


def _mean(xs):
    return sum(xs) / len(xs)


def _sd(xs):
    return statistics.stdev(xs) if len(xs) > 1 else 0.0


def _quantile(sorted_xs, q):
    if not sorted_xs:
        raise ValidationError("quantile of empty series")
    if len(sorted_xs) == 1:
        return sorted_xs[0]
    pos = q * (len(sorted_xs) - 1)
    lo, hi = int(math.floor(pos)), int(math.ceil(pos))
    if lo == hi:
        return sorted_xs[lo]
    return sorted_xs[lo] + (sorted_xs[hi] - sorted_xs[lo]) * (pos - lo)


def _z(alpha):
    return statistics.NormalDist().inv_cdf(1 - alpha / 2)


def _mean_ci(xs, alpha=0.05):
    """Normal-approximation CI for a mean (labelled as such in outputs)."""
    n = len(xs)
    m = _mean(xs)
    if n < 2:
        return {"mean": m, "n": n, "ci_low": None, "ci_high": None,
                "method": "normal approximation (needs n>=2)"}
    half = _z(alpha) * _sd(xs) / math.sqrt(n)
    return {"mean": m, "n": n, "sd": _sd(xs), "ci_low": m - half,
            "ci_high": m + half, "alpha": alpha,
            "method": "normal approximation"}


def _diff_ci(a, b, alpha=0.05):
    """CI for mean(a)-mean(b), independent samples, normal approximation."""
    d = _mean(a) - _mean(b)
    if len(a) < 2 or len(b) < 2:
        return {"difference": d, "ci_low": None, "ci_high": None,
                "method": "normal approximation (needs n>=2 per group)"}
    se = math.sqrt(_sd(a) ** 2 / len(a) + _sd(b) ** 2 / len(b))
    half = _z(alpha) * se
    return {"difference": d, "ci_low": d - half, "ci_high": d + half,
            "se": se, "alpha": alpha, "method": "normal approximation (Welch SE)"}


def _cohens_d(a, b):
    if len(a) < 2 or len(b) < 2:
        return None
    pooled = math.sqrt(((len(a) - 1) * _sd(a) ** 2 +
                        (len(b) - 1) * _sd(b) ** 2) / (len(a) + len(b) - 2))
    return (_mean(a) - _mean(b)) / pooled if pooled else None


def _bootstrap_ci(values, seed=42, n_boot=1000, alpha=0.05):
    xs = _nums(values, "values", min_len=2)
    if not (10 <= int(n_boot) <= 20000):
        raise ValidationError("n_boot must be in [10, 20000]")
    rng = random.Random(int(seed))
    n = len(xs)
    stats = sorted(_mean([xs[rng.randrange(n)] for _ in range(n)])
                   for _ in range(int(n_boot)))
    return {"estimate": _mean(xs), "ci_low": _quantile(stats, alpha / 2),
            "ci_high": _quantile(stats, 1 - alpha / 2),
            "bootstrap_se": _sd(stats), "n": n, "n_boot": int(n_boot),
            "seed": int(seed), "alpha": alpha,
            "method": "percentile bootstrap of the mean"}


def _state(params, key, default):
    st = params.get(key)
    if st is None:
        return copy.deepcopy(default)
    if not isinstance(st, dict):
        raise ValidationError(f"'{key}' state must be an object")
    return copy.deepcopy(st)


def _label(params):
    """Exploratory vs confirmatory labelling for post-hoc outputs."""
    lab = params.get("analysis_label", "exploratory")
    if lab not in ("exploratory", "confirmatory"):
        raise ValidationError("analysis_label must be exploratory|confirmatory")
    if lab == "confirmatory" and not params.get("preregistration_id"):
        raise ValidationError(
            "confirmatory label requires a preregistration_id; "
            "otherwise the analysis is exploratory")
    return {"analysis_label": lab,
            "preregistration_id": params.get("preregistration_id"),
            "label_note": ("Hypothesis-generating; not confirmatory evidence."
                           if lab == "exploratory" else
                           "Labelled confirmatory by the host agent against "
                           "the supplied preregistration id.")}


# --------------------------------------------------------------------------
# metrics / evaluator core
# --------------------------------------------------------------------------

def _ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    ranks = [0.0] * len(xs)
    i = 0
    while i < len(xs):
        j = i
        while j + 1 < len(xs) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        avg = (i + j) / 2 + 1
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def _pearson(a, b):
    ma, mb = _mean(a), _mean(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = math.sqrt(sum((x - ma) ** 2 for x in a) *
                    sum((y - mb) ** 2 for y in b))
    if den == 0:
        raise ValidationError("correlation undefined for a constant series")
    return num / den


# metric -> (direction, needs_targets)
METRICS = {
    "accuracy": "higher", "balanced_accuracy": "higher",
    "precision": "higher", "recall": "higher", "f1": "higher",
    "auc": "higher", "r2": "higher", "pearson": "higher",
    "spearman": "higher", "mae": "lower", "mse": "lower",
    "rmse": "lower", "log_loss": "lower", "mean_value": "higher",
}


def _metric(metric, predictions, targets, mparams=None):
    """Compute a registered metric. Raises ValidationError on invalid input
    (length mismatch, empty, non-finite, out-of-range probabilities, ...)."""
    mparams = mparams or {}
    if metric not in METRICS:
        raise ValidationError(f"unknown metric '{metric}'; "
                              f"registered: {sorted(METRICS)}")
    if not isinstance(predictions, list) or not predictions:
        raise ValidationError("predictions must be a non-empty list")
    if metric == "mean_value":
        return _mean(_nums(predictions, "predictions"))
    if not isinstance(targets, list) or len(targets) != len(predictions):
        raise ValidationError("targets must be a list the same length as "
                              "predictions")
    if metric in ("accuracy", "balanced_accuracy", "precision", "recall", "f1"):
        allowed = mparams.get("allowed_labels")
        if allowed is not None:
            for v in list(predictions) + list(targets):
                if v not in allowed:
                    raise ValidationError(f"label {v!r} not in allowed_labels")
        if metric == "accuracy":
            return sum(1 for p, t in zip(predictions, targets) if p == t) \
                / len(targets)
        if metric == "balanced_accuracy":
            classes = sorted(set(targets), key=str)
            recalls = []
            for c in classes:
                idx = [i for i, t in enumerate(targets) if t == c]
                recalls.append(sum(1 for i in idx if predictions[i] == c)
                               / len(idx))
            return _mean(recalls)
        pos = mparams.get("positive_label", 1)
        tp = sum(1 for p, t in zip(predictions, targets) if p == pos and t == pos)
        fp = sum(1 for p, t in zip(predictions, targets) if p == pos and t != pos)
        fn = sum(1 for p, t in zip(predictions, targets) if p != pos and t == pos)
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        if metric == "precision":
            return prec
        if metric == "recall":
            return rec
        return 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    p = _nums(predictions, "predictions")
    t = _nums(targets, "targets")
    if metric == "mae":
        return _mean([abs(a - b) for a, b in zip(p, t)])
    if metric == "mse":
        return _mean([(a - b) ** 2 for a, b in zip(p, t)])
    if metric == "rmse":
        return math.sqrt(_mean([(a - b) ** 2 for a, b in zip(p, t)]))
    if metric == "r2":
        ss_tot = sum((b - _mean(t)) ** 2 for b in t)
        if ss_tot == 0:
            raise ValidationError("r2 undefined for constant targets")
        return 1 - sum((a - b) ** 2 for a, b in zip(p, t)) / ss_tot
    if metric == "log_loss":
        pos = mparams.get("positive_label", 1)
        eps = 1e-15
        total = 0.0
        for prob, target in zip(p, t):
            if not 0.0 <= prob <= 1.0:
                raise ValidationError("log_loss probabilities must be in [0,1]")
            y = 1.0 if target == pos else 0.0
            prob = min(max(prob, eps), 1 - eps)
            total += -(y * math.log(prob) + (1 - y) * math.log(1 - prob))
        return total / len(p)
    if metric == "auc":
        pos = mparams.get("positive_label", 1)
        labels = [1 if x == pos else 0 for x in t]
        n_pos, n_neg = sum(labels), len(labels) - sum(labels)
        if not n_pos or not n_neg:
            raise ValidationError("auc needs both classes present")
        ranks = _ranks(p)
        return (sum(r for r, y in zip(ranks, labels) if y)
                - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg)
    if metric == "pearson":
        return _pearson(p, t)
    if metric == "spearman":
        return _pearson(_ranks(p), _ranks(t))
    raise ValidationError(f"unimplemented metric {metric}")  # pragma: no cover


def _evaluator_def(params):
    ev = params.get("evaluator")
    if not isinstance(ev, dict):
        raise ValidationError("'evaluator' definition object is required")
    metric = ev.get("metric")
    if metric not in METRICS:
        raise ValidationError(f"evaluator.metric must be one of {sorted(METRICS)}")
    direction = ev.get("direction", METRICS[metric])
    if direction not in ("higher", "lower"):
        raise ValidationError("evaluator.direction must be higher|lower")
    definition = {"id": ev.get("id") or f"evaluator-{_hash(ev)[:12]}",
                  "metric": metric, "direction": direction,
                  "metric_params": ev.get("metric_params", {}),
                  "description": ev.get("description", ""),
                  "version": ev.get("version", "1")}
    return definition


def _check_evaluator_hash(params, definition):
    claimed = (params.get("evaluator") or {}).get("content_hash") \
        or params.get("evaluator_hash")
    actual = _hash(definition)
    if claimed and claimed != actual:
        raise ValidationError(
            "evaluator content hash mismatch: the definition was modified "
            "after registration/sealing",
            details={"claimed": claimed, "actual": actual})
    return actual


def _paired_bootstrap_metric(metric, cand, base, targets, mparams,
                             seed=42, n_boot=1000, alpha=0.05):
    n = len(targets) if targets else len(cand)
    if n < 2:
        raise ValidationError("paired bootstrap needs >= 2 items")
    if not (10 <= int(n_boot) <= 5000):
        raise ValidationError("n_boot must be in [10, 5000]")
    rng = random.Random(int(seed))
    diffs = []
    for _ in range(int(n_boot)):
        idx = [rng.randrange(n) for _ in range(n)]
        try:
            c = _metric(metric, [cand[i] for i in idx],
                        [targets[i] for i in idx] if targets else None, mparams)
            b = _metric(metric, [base[i] for i in idx],
                        [targets[i] for i in idx] if targets else None, mparams)
        except ValidationError:
            continue  # e.g. resample lost a class / constant targets
        diffs.append(c - b)
    if len(diffs) < 10:
        raise ValidationError("too few valid bootstrap resamples for this metric")
    diffs.sort()
    return {"difference": None,  # filled by caller with the point estimate
            "ci_low": _quantile(diffs, alpha / 2),
            "ci_high": _quantile(diffs, 1 - alpha / 2),
            "bootstrap_se": _sd(diffs), "valid_resamples": len(diffs),
            "n_boot": int(n_boot), "seed": int(seed), "alpha": alpha,
            "method": "paired percentile bootstrap (resample items, "
                      "recompute both metrics)"}


# --------------------------------------------------------------------------
# research task contract + rubric
# --------------------------------------------------------------------------

_TASK_REQUIRED = ("objective", "question", "hypotheses", "constraints",
                  "datasets", "protocol", "editable_artifacts",
                  "protected_artifacts", "metrics", "rubric", "baselines",
                  "compute_budget", "reproducibility", "acceptance_criteria",
                  "ethics")


def _task_issues(task):
    issues, warnings = [], []
    if not isinstance(task, dict):
        raise ValidationError("'task' must be an object")
    for key in _TASK_REQUIRED:
        if key not in task or task[key] in (None, "", []):
            issues.append(f"missing or empty required field '{key}'")
    for key in ("objective", "question", "protocol", "ethics"):
        if key in task and not isinstance(task[key], str):
            issues.append(f"'{key}' must be a string")
    for key in ("hypotheses", "constraints", "datasets", "editable_artifacts",
                "protected_artifacts", "baselines", "acceptance_criteria"):
        if key in task and not isinstance(task[key], list):
            issues.append(f"'{key}' must be a list")
    edit = set(task.get("editable_artifacts") or [])
    prot = set(task.get("protected_artifacts") or [])
    if edit & prot:
        issues.append(f"artifacts both editable and protected: {sorted(edit & prot)}")
    metrics = task.get("metrics") or []
    if isinstance(metrics, list):
        for m in metrics:
            if not isinstance(m, dict) or not m.get("name"):
                issues.append("each metric needs a name")
            elif m.get("direction", "higher") not in ("higher", "lower"):
                issues.append(f"metric {m['name']}: direction must be higher|lower")
            elif m["name"] not in METRICS:
                warnings.append(f"metric '{m['name']}' is not a registered "
                                "evaluator metric; host agent must score it")
    rubric = task.get("rubric") or []
    if isinstance(rubric, list) and rubric:
        weights = []
        for r in rubric:
            if not isinstance(r, dict) or not r.get("criterion"):
                issues.append("each rubric entry needs a criterion")
                continue
            w = r.get("weight")
            if isinstance(w, bool) or not isinstance(w, (int, float)) or w <= 0:
                issues.append(f"rubric '{r['criterion']}': weight must be > 0")
            else:
                weights.append(float(w))
            if not r.get("evidence_required", True):
                warnings.append(f"rubric '{r['criterion']}': evidence not "
                                "required — scores will be unauditable")
        if weights and abs(sum(weights) - 1.0) > 1e-6:
            warnings.append(f"rubric weights sum to {sum(weights):.4g}, not 1; "
                            "scoring normalizes by the sum")
    budget = task.get("compute_budget")
    if isinstance(budget, dict):
        for k, v in budget.items():
            if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0:
                issues.append(f"compute_budget.{k} must be a non-negative number")
    elif budget is not None:
        issues.append("'compute_budget' must be an object of numeric limits")
    repro = task.get("reproducibility")
    if isinstance(repro, dict):
        for k in ("seeds", "environment"):
            if k not in repro:
                warnings.append(f"reproducibility.{k} not specified")
    elif repro is not None:
        issues.append("'reproducibility' must be an object")
    if not task.get("baselines"):
        warnings.append("no baselines: results will have nothing to beat")
    return issues, warnings


def task_validate(params, ctx):
    task = _req(params, "task")
    issues, warnings = _task_issues(task)
    return {"valid": not issues, "issues": issues, "warnings": warnings,
            "task_hash": _hash(task),
            "required_fields": list(_TASK_REQUIRED),
            "note": "Validation and hashing only; the host agent owns the "
                    "objective, hypotheses and acceptance judgment."}


def task_register(params, ctx):
    task = _req(params, "task")
    issues, warnings = _task_issues(task)
    if issues:
        raise ValidationError("task contract is invalid",
                              details={"issues": issues})
    digest = _hash(task)
    record = {"task_id": task.get("id") or f"task-{digest[:12]}",
              "task_hash": digest, "version": task.get("version", "1"),
              "registered_at": params.get("registered_at", time.time()),
              "task": copy.deepcopy(task), "warnings": warnings,
              "immutable_note": "Any later edit changes task_hash; register "
                                "a new version instead of mutating."}
    return {"task_record": record}


def rubric_score(params, ctx):
    rubric = _req(params, "rubric")
    scores = _req(params, "scores")
    if not isinstance(rubric, list) or not rubric:
        raise ValidationError("rubric must be a non-empty list")
    if not isinstance(scores, dict):
        raise ValidationError("scores must be an object keyed by criterion")
    rows, total_w, weighted = [], 0.0, 0.0
    for r in rubric:
        crit = r.get("criterion")
        if not crit:
            raise ValidationError("each rubric entry needs a criterion")
        w = _num(r.get("weight"), f"rubric '{crit}' weight")
        if w <= 0:
            raise ValidationError(f"rubric '{crit}': weight must be > 0")
        max_score = _num(r.get("max_score", 1), f"rubric '{crit}' max_score")
        if max_score <= 0:
            raise ValidationError(f"rubric '{crit}': max_score must be > 0")
        entry = scores.get(crit)
        if entry is None:
            if not params.get("allow_missing"):
                raise ValidationError(f"missing score for criterion '{crit}'")
            entry = {"score": 0, "evidence": [], "missing": True}
        if not isinstance(entry, dict) or "score" not in entry:
            raise ValidationError(f"score for '{crit}' must be "
                                  "{score, evidence:[...]}")
        score = _num(entry["score"], f"score for '{crit}'")
        if not 0 <= score <= max_score:
            raise ValidationError(f"score for '{crit}' outside [0, {max_score}]")
        evidence = entry.get("evidence") or []
        if r.get("evidence_required", True) and not entry.get("missing") \
                and not evidence:
            raise ValidationError(
                f"criterion '{crit}' requires evidence links per score")
        frac = score / max_score
        rows.append({"criterion": crit, "weight": w, "score": score,
                     "max_score": max_score, "fraction": frac,
                     "evidence": evidence,
                     "missing": bool(entry.get("missing"))})
        total_w += w
        weighted += w * frac
    total = weighted / total_w
    return {"total_fraction": total, "total_percent": 100 * total,
            "criteria": rows, "weights_sum": total_w,
            "method": "weighted mean of per-criterion fractions; evidence "
                      "required per score unless the rubric waives it"}


# --------------------------------------------------------------------------
# evaluator infrastructure
# --------------------------------------------------------------------------

def evaluator_register(params, ctx):
    definition = _evaluator_def(params)
    return {"evaluator": {**definition, "content_hash": _hash(definition)},
            "immutable_note": "The content hash pins this exact definition; "
                              "any change is a different evaluator."}


def evaluator_validate(params, ctx):
    """Determinism replay + deliberately-invalid (adversarial) cases."""
    definition = _evaluator_def(params)
    digest = _check_evaluator_hash(params, definition)
    metric, mp = definition["metric"], definition["metric_params"]
    checks = []
    sample = params.get("sample")
    if sample:
        preds, targets = sample.get("predictions"), sample.get("targets")
        first = _metric(metric, preds, targets, mp)
        second = _metric(metric, copy.deepcopy(preds),
                         copy.deepcopy(targets), mp)
        checks.append({"check": "determinism_replay",
                       "passed": first == second,
                       "score_first": first, "score_second": second})
    adversarial = []
    for case in params.get("adversarial_cases", []):
        expect = case.get("expect", "reject")
        if expect not in ("reject", "score_at_most", "score_at_least"):
            raise ValidationError(f"adversarial case '{case.get('name')}': "
                                  "expect must be reject|score_at_most|score_at_least")
        try:
            score = _metric(metric, case.get("predictions"),
                            case.get("targets"), mp)
            rejected = False
        except ValidationError as e:
            score, rejected = None, True
            reason = e.message
        if expect == "reject":
            passed = rejected
        elif rejected:
            passed = False
        elif expect == "score_at_most":
            passed = score <= _num(case.get("threshold"), "threshold")
        else:
            passed = score >= _num(case.get("threshold"), "threshold")
        adversarial.append({"name": case.get("name"), "expect": expect,
                            "rejected": rejected, "score": score,
                            "passed": passed,
                            **({"reason": reason} if rejected else {})})
    all_passed = all(c["passed"] for c in checks) and \
        all(a["passed"] for a in adversarial)
    return {"evaluator_id": definition["id"], "content_hash": digest,
            "checks": checks, "adversarial_cases": adversarial,
            "valid": all_passed,
            "note": "Determinism is verified by repeated computation over "
                    "supplied predictions; no arbitrary code is executed."}


def evaluator_evaluate(params, ctx):
    definition = _evaluator_def(params)
    digest = _check_evaluator_hash(params, definition)
    score = _metric(definition["metric"], _req(params, "predictions"),
                    params.get("targets"), definition["metric_params"])
    return {"evaluator_id": definition["id"], "content_hash": digest,
            "metric": definition["metric"], "direction": definition["direction"],
            "score": score,
            "n": len(params["predictions"]),
            "label": params.get("label", "candidate")}


def evaluator_baseline_compare(params, ctx):
    definition = _evaluator_def(params)
    digest = _check_evaluator_hash(params, definition)
    metric, mp = definition["metric"], definition["metric_params"]
    cand, base = _req(params, "predictions"), _req(params, "baseline_predictions")
    targets = params.get("targets")
    cand_score = _metric(metric, cand, targets, mp)
    base_score = _metric(metric, base, targets, mp)
    diff = cand_score - base_score
    better = diff > 0 if definition["direction"] == "higher" else diff < 0
    out = {"evaluator_id": definition["id"], "content_hash": digest,
           "metric": metric, "direction": definition["direction"],
           "candidate_score": cand_score, "baseline_score": base_score,
           "baseline_label": params.get("baseline_label", "baseline"),
           "difference": diff,
           "relative_difference": (diff / abs(base_score)
                                   if base_score else None),
           "candidate_better": bool(better and diff != 0),
           "baseline_record": {"label": params.get("baseline_label", "baseline"),
                               "score": base_score,
                               "predictions_hash": _hash(base),
                               "evaluator_hash": digest}}
    if params.get("bootstrap", True):
        boot = _paired_bootstrap_metric(
            metric, cand, base, targets, mp,
            seed=params.get("seed", 42), n_boot=params.get("n_boot", 1000),
            alpha=params.get("alpha", 0.05))
        boot["difference"] = diff
        boot["ci_excludes_zero"] = boot["ci_low"] > 0 or boot["ci_high"] < 0
        out["paired_bootstrap"] = boot
    return out


# --------------------------------------------------------------------------
# sealed evaluation
# --------------------------------------------------------------------------

def _dataset_parts(params):
    ds = params.get("dataset")
    if not isinstance(ds, dict):
        raise ValidationError("'dataset' object is required "
                              "({id, records|targets, ...})")
    if "records" not in ds and "targets" not in ds:
        raise ValidationError("dataset needs 'records' or 'targets' content "
                              "to hash (a bare id cannot be sealed)")
    return ds


def _split_ids(params, ds=None):
    split = params.get("split") or {}
    dev = list(split.get("dev_ids", []))
    final = list(split.get("final_ids", []))
    if set(dev) & set(final):
        raise ValidationError("dev and final splits overlap: "
                              f"{sorted(set(dev) & set(final), key=str)}")
    return dev, final


def sealed_seal(params, ctx):
    definition = _evaluator_def(params)
    ev_hash = _check_evaluator_hash(params, definition)
    ds = _dataset_parts(params)
    dev, final = _split_ids(params, ds)
    manifest = {"seal_id": params.get("seal_id")
                or f"seal-{_hash([ev_hash, _hash(ds)])[:12]}",
                "evaluator": {**definition, "content_hash": ev_hash},
                "evaluator_hash": ev_hash,
                "dataset_id": ds.get("id"),
                "dataset_hash": _hash(ds),
                "split": {"dev_ids": dev, "final_ids": final},
                "sealed_at": params.get("sealed_at", time.time()),
                "phase": "sealed"}
    manifest["manifest_hash"] = _hash({k: v for k, v in manifest.items()})
    return {"manifest": manifest,
            "note": "Sealing pins evaluator+dataset by hash. It cannot stop "
                    "a host agent reading data it already holds; it makes "
                    "tampering and dev-phase holdout access detectable."}


def sealed_split_register(params, ctx):
    state = _state(params, "state", {"splits": {}, "access_log": []})
    name = _req(params, "name")
    dev = list(params.get("dev_ids", []))
    final = list(params.get("final_ids", []))
    if set(dev) & set(final):
        raise ValidationError("dev and final splits overlap")
    if name in state["splits"] and not params.get("replace"):
        raise ValidationError(f"split '{name}' already registered "
                              "(pass replace=true to overwrite explicitly)")
    state["splits"][name] = {"dev_ids": dev, "final_ids": final,
                             "dev_count": len(dev), "final_count": len(final),
                             "split_hash": _hash({"dev": dev, "final": final})}
    return {"state": state, "split": state["splits"][name]}


def _access_audit(log):
    violations = [e for e in log
                  if e.get("split") == "final" and e.get("phase") == "dev"]
    return {"access_count": len(log),
            "final_accesses": sum(1 for e in log if e.get("split") == "final"),
            "dev_phase_final_accesses": violations,
            "holdout_clean": not violations}


def sealed_access_record(params, ctx):
    state = _state(params, "state", {"splits": {}, "access_log": []})
    split = _req(params, "split")
    phase = _req(params, "phase")
    if split not in ("dev", "final"):
        raise ValidationError("split must be dev|final")
    if phase not in ("dev", "final"):
        raise ValidationError("phase must be dev|final")
    entry = {"split": split, "phase": phase,
             "actor": params.get("actor", "host-agent"),
             "purpose": params.get("purpose", ""),
             "timestamp": params.get("timestamp", time.time())}
    state.setdefault("access_log", []).append(entry)
    return {"state": state, "entry": entry,
            "audit": _access_audit(state["access_log"]),
            "warning": ("FINAL split accessed during DEV phase: holdout is "
                        "compromised for sealed final evaluation."
                        if split == "final" and phase == "dev" else None)}


def _verify_manifest(params):
    manifest = _req(params, "manifest")
    if not isinstance(manifest, dict):
        raise ValidationError("'manifest' must be an object from sealed_seal")
    problems = []
    definition = _evaluator_def(params)
    if _hash(definition) != manifest.get("evaluator_hash"):
        problems.append("evaluator hash mismatch (evaluator changed after sealing)")
    ds = _dataset_parts(params)
    if _hash(ds) != manifest.get("dataset_hash"):
        problems.append("dataset hash mismatch (dataset changed after sealing)")
    body = {k: v for k, v in manifest.items() if k != "manifest_hash"}
    if manifest.get("manifest_hash") and _hash(body) != manifest["manifest_hash"]:
        problems.append("manifest hash mismatch (manifest itself was edited)")
    return manifest, definition, ds, problems


def sealed_verify(params, ctx):
    manifest, definition, ds, problems = _verify_manifest(params)
    return {"seal_id": manifest.get("seal_id"), "intact": not problems,
            "tamper_problems": problems,
            "evaluator_hash": manifest.get("evaluator_hash"),
            "dataset_hash": manifest.get("dataset_hash")}


def sealed_final_evaluate(params, ctx):
    manifest, definition, ds, problems = _verify_manifest(params)
    if problems:
        raise ValidationError("sealed final evaluation refused: tampering "
                              "detected", details={"problems": problems})
    state = params.get("state") or {}
    log = params.get("access_log", state.get("access_log", []))
    audit = _access_audit(log)
    if not audit["holdout_clean"]:
        raise ValidationError(
            "sealed final evaluation refused: final split was accessed "
            "during the dev phase",
            details={"violations": audit["dev_phase_final_accesses"]})
    metric, mp = definition["metric"], definition["metric_params"]
    targets = params.get("targets", ds.get("targets"))
    runs = params.get("prediction_runs")
    if runs:
        if not isinstance(runs, list) or not runs:
            raise ValidationError("prediction_runs must be a non-empty list")
        scores = [_metric(metric, r, targets, mp) for r in runs]
    else:
        scores = [_metric(metric, _req(params, "predictions"), targets, mp)]
    out = {"seal_id": manifest.get("seal_id"), "metric": metric,
           "direction": definition["direction"],
           "evaluator_hash": manifest["evaluator_hash"],
           "dataset_hash": manifest["dataset_hash"],
           "scores": scores, "score": _mean(scores),
           "repeated_evaluation": _mean_ci(scores, params.get("alpha", 0.05)),
           "access_audit": audit, "phase": "final",
           "note": "Final-phase evaluation under seal; repeated runs are "
                   "summarized, not cherry-picked."}
    if params.get("baseline_predictions") is not None:
        cand = runs[0] if runs else params["predictions"]
        base_score = _metric(metric, params["baseline_predictions"],
                             targets, mp)
        boot = _paired_bootstrap_metric(
            metric, cand, params["baseline_predictions"], targets, mp,
            seed=params.get("seed", 42), n_boot=params.get("n_boot", 1000),
            alpha=params.get("alpha", 0.05))
        boot["difference"] = scores[0] - base_score
        boot["ci_excludes_zero"] = boot["ci_low"] > 0 or boot["ci_high"] < 0
        out["baseline_score"] = base_score
        out["paired_bootstrap_vs_baseline"] = boot
    return out


def sealed_uncertainty(params, ctx):
    """Evaluation uncertainty: bootstrap CI of a metric over the dataset,
    plus repeated-run spread when several prediction sets are supplied."""
    definition = _evaluator_def(params)
    metric, mp = definition["metric"], definition["metric_params"]
    targets = params.get("targets")
    preds = _req(params, "predictions")
    score = _metric(metric, preds, targets, mp)
    n = len(targets) if targets else len(preds)
    if n < 2:
        raise ValidationError("uncertainty needs >= 2 items")
    rng = random.Random(int(params.get("seed", 42)))
    n_boot = int(params.get("n_boot", 1000))
    if not (10 <= n_boot <= 5000):
        raise ValidationError("n_boot must be in [10, 5000]")
    boot_scores = []
    for _ in range(n_boot):
        idx = [rng.randrange(n) for _ in range(n)]
        try:
            boot_scores.append(_metric(
                metric, [preds[i] for i in idx],
                [targets[i] for i in idx] if targets else None, mp))
        except ValidationError:
            continue
    if len(boot_scores) < 10:
        raise ValidationError("too few valid bootstrap resamples")
    boot_scores.sort()
    alpha = params.get("alpha", 0.05)
    out = {"metric": metric, "score": score, "n": n,
           "bootstrap_ci": {"ci_low": _quantile(boot_scores, alpha / 2),
                            "ci_high": _quantile(boot_scores, 1 - alpha / 2),
                            "bootstrap_se": _sd(boot_scores),
                            "valid_resamples": len(boot_scores),
                            "method": "percentile bootstrap over items"}}
    runs = params.get("prediction_runs")
    if runs:
        run_scores = [_metric(metric, r, targets, mp) for r in runs]
        out["repeated_runs"] = {"scores": run_scores,
                                **_mean_ci(run_scores, alpha)}
    return out


# --------------------------------------------------------------------------
# discovery / investigation
# --------------------------------------------------------------------------

def _candidates(params):
    raw = params.get("candidates")
    if raw is None and isinstance(params.get("state"), dict):
        raw = params["state"].get("candidates")
    if isinstance(raw, dict):
        return copy.deepcopy(raw)
    if isinstance(raw, list):
        out = {}
        for c in raw:
            if not isinstance(c, dict) or not c.get("id"):
                raise ValidationError("each candidate needs an id")
            out[c["id"]] = copy.deepcopy(c)
        return out
    return {}


def _lineage(cands, cid):
    chain, seen, cur = [], set(), cid
    while cur is not None:
        if cur in seen:
            raise ValidationError(f"candidate lineage cycle at {cur}")
        seen.add(cur)
        if cur not in cands:
            raise ValidationError(f"unknown candidate/parent '{cur}'")
        chain.append(cur)
        cur = cands[cur].get("parent_id")
    return list(reversed(chain))


def candidate_register(params, ctx):
    state = _state(params, "state", {"candidates": {}})
    cands = _candidates({"candidates": state.get("candidates", {})})
    cand = _req(params, "candidate")
    if not isinstance(cand, dict) or not cand.get("id"):
        raise ValidationError("candidate needs an id")
    cid = cand["id"]
    if cid in cands and not params.get("replace"):
        raise ValidationError(f"candidate '{cid}' already registered")
    parent = cand.get("parent_id")
    if parent is not None and parent not in cands:
        raise ValidationError(f"parent candidate '{parent}' is not registered")
    record = {"id": cid, "parent_id": parent,
              "description": cand.get("description", ""),
              "score": (_num(cand["score"], "candidate score")
                        if cand.get("score") is not None else None),
              "status": cand.get("status", "active"),
              "branch": cand.get("branch"),
              "metadata": cand.get("metadata", {})}
    if record["status"] not in ("active", "explored", "pruned", "selected"):
        raise ValidationError("status must be active|explored|pruned|selected")
    cands[cid] = record
    state["candidates"] = cands
    return {"state": state, "candidate": record,
            "lineage": _lineage(cands, cid),
            "candidate_count": len(cands)}


def candidate_tree(params, ctx):
    cands = _candidates(params)
    if not cands:
        raise ValidationError("no candidates supplied (state or candidates)")
    children = defaultdict(list)
    roots = []
    for cid, c in cands.items():
        parent = c.get("parent_id")
        if parent is None:
            roots.append(cid)
        else:
            if parent not in cands:
                raise ValidationError(f"candidate {cid}: unknown parent {parent}")
            children[parent].append(cid)
    for cid in cands:  # cycle check via lineage
        _lineage(cands, cid)
    leaves = [cid for cid in cands if not children.get(cid)]
    scored = [(c["score"], cid) for cid, c in cands.items()
              if c.get("score") is not None]
    best = max(scored)[1] if scored else None
    out = {"roots": roots, "leaves": leaves,
           "children": {k: v for k, v in children.items()},
           "depth": {cid: len(_lineage(cands, cid)) - 1 for cid in cands},
           "best_candidate": best,
           "best_lineage": _lineage(cands, best) if best else None,
           "candidate_count": len(cands)}
    current = params.get("current_id")
    if current:
        if current not in cands:
            raise ValidationError(f"unknown current candidate '{current}'")
        # Backtrack candidates: scored nodes not on the current lineage,
        # best first — branches the host agent may return to.
        on_path = set(_lineage(cands, current))
        backtrack = sorted(
            ({"id": cid, "score": c["score"], "status": c.get("status")}
             for cid, c in cands.items()
             if cid not in on_path and c.get("score") is not None
             and c.get("status") != "pruned"),
            key=lambda r: -r["score"])
        out["current_lineage"] = _lineage(cands, current)
        out["backtrack_candidates"] = backtrack
        out["note"] = ("Backtrack list is bookkeeping ranked by recorded "
                       "score; whether to backtrack is the host agent's call.")
    return out


def search_history(params, ctx):
    state = _state(params, "state", {"history": []})
    history = state.setdefault("history", [])
    event = params.get("event")
    if event is not None:
        if not isinstance(event, dict) or "action" not in event:
            raise ValidationError("event needs an action")
        entry = {"step": len(history), "action": event["action"],
                 "candidate_id": event.get("candidate_id"),
                 "score": (_num(event["score"], "event score")
                           if event.get("score") is not None else None),
                 "note": event.get("note", ""),
                 "timestamp": event.get("timestamp", time.time())}
        history.append(entry)
    direction = params.get("direction", "higher")
    if direction not in ("higher", "lower"):
        raise ValidationError("direction must be higher|lower")
    best_curve, best, improvements = [], None, 0
    for e in history:
        if e.get("score") is not None:
            if best is None or (e["score"] > best if direction == "higher"
                                else e["score"] < best):
                if best is not None:
                    improvements += 1
                best = e["score"]
            best_curve.append({"step": e["step"], "best_so_far": best})
    return {"state": state, "events": len(history), "best_score": best,
            "improvements": improvements, "best_so_far_curve": best_curve,
            "direction": direction}


def ucb_rank(params, ctx):
    cands = _req(params, "candidates")
    if not isinstance(cands, list) or not cands:
        raise ValidationError("candidates must be a non-empty list")
    c = _num(params.get("exploration_c", math.sqrt(2)), "exploration_c")
    if c < 0:
        raise ValidationError("exploration_c must be >= 0")
    rows = []
    for cand in cands:
        if not isinstance(cand, dict) or not cand.get("id"):
            raise ValidationError("each candidate needs an id")
        if cand.get("scores") is not None:
            scores = _nums(cand["scores"], f"scores for {cand['id']}", min_len=0)
            visits, mean = len(scores), (_mean(scores) if scores else None)
        else:
            visits = int(cand.get("visits", 0))
            if visits < 0:
                raise ValidationError("visits must be >= 0")
            if cand.get("reward_sum") is not None:
                mean = (_num(cand["reward_sum"], "reward_sum") / visits
                        if visits else None)
            elif cand.get("mean_reward") is not None:
                mean = _num(cand["mean_reward"], "mean_reward")
            else:
                mean = None
        rows.append({"id": cand["id"], "visits": visits, "mean_reward": mean})
    total = params.get("total_visits")
    total = int(total) if total is not None else sum(r["visits"] for r in rows)
    if total < 1:
        total = 1
    for r in rows:
        if r["visits"] == 0 or r["mean_reward"] is None:
            r["ucb"] = None
            r["exploration_bonus"] = None
            r["unvisited"] = True
        else:
            bonus = c * math.sqrt(math.log(total) / r["visits"]) \
                if total > 1 else 0.0
            r["exploration_bonus"] = bonus
            r["ucb"] = r["mean_reward"] + bonus
            r["unvisited"] = False
    # Unvisited first (infinite UCB), then by UCB descending.
    ranked = sorted(rows, key=lambda r: (not r["unvisited"],
                                         -(r["ucb"] if r["ucb"] is not None
                                           else 0.0)))
    for i, r in enumerate(ranked):
        r["rank"] = i + 1
    return {"ranked": ranked, "total_visits": total, "exploration_c": c,
            "recommended_next": ranked[0]["id"],
            "method": "UCB1: mean + c*sqrt(ln(total_visits)/visits); "
                      "unvisited candidates rank first",
            "note": "Ranking instrument only; the host agent decides."}


def convergence_assess(params, ctx):
    series = _nums(_req(params, "series"), "series", min_len=3)
    window = int(params.get("window", min(5, len(series))))
    if not 2 <= window <= len(series):
        raise ValidationError("window must be in [2, len(series)]")
    tol = _num(params.get("tolerance", 1e-3), "tolerance")
    direction = params.get("direction", "higher")
    tail = series[-window:]
    # least-squares slope over the tail
    xs = list(range(window))
    slope = _pearson(xs, tail) * (_sd(tail) / _sd(xs)) if _sd(tail) else 0.0
    scale = max(abs(_mean(tail)), 1e-12)
    rel_change = (tail[-1] - tail[0]) / scale
    plateau = abs(rel_change) <= tol and abs(slope) / scale <= tol
    best = max(series) if direction == "higher" else min(series)
    return {"n": len(series), "window": window, "tail": tail,
            "tail_slope_per_step": slope,
            "tail_relative_change": rel_change,
            "plateau": bool(plateau), "tolerance": tol,
            "best": best, "best_index": series.index(best),
            "last": series[-1],
            "gap_to_best": abs(series[-1] - best),
            "method": "plateau if tail relative change and normalized slope "
                      "are both within tolerance",
            "note": "A plateau in this series is not proof of a global optimum."}


def negative_results(params, ctx):
    state = _state(params, "state", {"negative_results": []})
    records = state.setdefault("negative_results", [])
    record = params.get("record")
    if record is not None:
        if not isinstance(record, dict) or not record.get("id") \
                or not record.get("finding"):
            raise ValidationError("record needs id and finding")
        if any(r["id"] == record["id"] for r in records):
            raise ValidationError(f"negative result '{record['id']}' exists")
        entry = {"id": record["id"], "finding": record["finding"],
                 "hypothesis_id": record.get("hypothesis_id"),
                 "reason": record.get("reason", "unspecified"),
                 "evidence": record.get("evidence", []),
                 "timestamp": record.get("timestamp", time.time())}
        records.append(entry)
    by_reason = dict(Counter(r.get("reason", "unspecified") for r in records))
    return {"state": state, "count": len(records), "by_reason": by_reason,
            "records": records,
            "note": "Negative results are preserved, not discarded."}


def research_memory(params, ctx):
    state = _state(params, "state", {"notes": []})
    notes = state.setdefault("notes", [])
    note = params.get("note")
    if note is not None:
        if not isinstance(note, dict) or not note.get("text"):
            raise ValidationError("note needs text")
        if not note.get("provenance"):
            raise ValidationError("note needs provenance (source/author/run id)")
        entry = {"id": note.get("id") or f"note-{len(notes) + 1}",
                 "text": note["text"], "provenance": note["provenance"],
                 "tags": note.get("tags", []),
                 "candidate_id": note.get("candidate_id"),
                 "timestamp": note.get("timestamp", time.time())}
        if any(n["id"] == entry["id"] for n in notes):
            raise ValidationError(f"note '{entry['id']}' exists")
        notes.append(entry)
    out = {"state": state, "note_count": len(notes)}
    query = params.get("query")
    if query:
        q = set(re.findall(r"\w+", query.lower()))
        if not q:
            raise ValidationError("empty query")
        scored = []
        for n in notes:
            toks = set(re.findall(r"\w+", n["text"].lower())) \
                | set(t.lower() for t in n.get("tags", []))
            scored.append({"id": n["id"], "overlap": len(q & toks),
                           "score": len(q & toks) / len(q), "note": n})
        scored.sort(key=lambda r: -r["score"])
        out["matches"] = [s for s in scored if s["overlap"] > 0][
            :int(params.get("top_k", 5))]
        out["method"] = "token-overlap ranking over structured notes"
    return out


def _tokens(text):
    return re.findall(r"\w+", (text or "").lower())


def novelty_check(params, ctx):
    candidate = _req(params, "candidate_text")
    prior = _req(params, "prior_work")
    if not isinstance(prior, list) or not prior:
        raise ValidationError("prior_work must be a non-empty list of {id, text}")
    docs = [_tokens(d.get("text", "")) for d in prior]
    cand_toks = _tokens(candidate)
    if not cand_toks:
        raise ValidationError("candidate_text has no tokens")
    df = Counter()
    for toks in docs + [cand_toks]:
        df.update(set(toks))
    n_docs = len(docs) + 1

    def vec(toks):
        tf = Counter(toks)
        return {t: (c / len(toks)) * (math.log((n_docs + 1) / (df[t] + 1)) + 1)
                for t, c in tf.items()} if toks else {}

    cv = vec(cand_toks)
    cnorm = math.sqrt(sum(v * v for v in cv.values())) or 1.0
    rows = []
    for d, toks in zip(prior, docs):
        dv = vec(toks)
        dnorm = math.sqrt(sum(v * v for v in dv.values())) or 1.0
        cos = sum(cv[t] * dv.get(t, 0.0) for t in cv) / (cnorm * dnorm)
        rows.append({"id": d.get("id"), "similarity": cos,
                     "shared_terms": sorted(set(cand_toks) & set(toks))[:20]})
    rows.sort(key=lambda r: -r["similarity"])
    threshold = _num(params.get("similarity_threshold", 0.5), "threshold")
    return {"ranked_prior_work": rows,
            "max_similarity": rows[0]["similarity"],
            "closest_prior_id": rows[0]["id"],
            "lexically_close": rows[0]["similarity"] >= threshold,
            "method": "TF-IDF cosine similarity (lexical)",
            "note": "Lexical similarity only — NOT semantic proof of novelty "
                    "or non-novelty. Absence of close matches in a supplied "
                    "list never proves novelty."}


# --------------------------------------------------------------------------
# ablation / replication
# --------------------------------------------------------------------------

def ablation_plan(params, ctx):
    mode = _req(params, "mode")
    if mode not in ("removal", "substitution", "parameter", "feature",
                    "factorial"):
        raise ValidationError("mode must be removal|substitution|parameter|"
                              "feature|factorial")
    runs = [{"run_id": "full", "kind": "baseline", "config": {}}]
    if mode in ("removal", "feature"):
        components = _req(params, "components")
        if not isinstance(components, list) or not components:
            raise ValidationError("components must be a non-empty list")
        for comp in components:
            runs.append({"run_id": f"without-{comp}", "kind": mode,
                         "changed": comp,
                         "config": {comp: "removed" if mode == "removal"
                                    else "disabled"}})
        if params.get("include_pairs") and len(components) <= 12:
            for a, b in itertools.combinations(components, 2):
                runs.append({"run_id": f"without-{a}-{b}", "kind": mode,
                             "changed": [a, b],
                             "config": {a: "removed", b: "removed"}})
    elif mode == "substitution":
        subs = _req(params, "substitutions")  # {component: [alternatives]}
        if not isinstance(subs, dict) or not subs:
            raise ValidationError("substitutions must be {component: [alts]}")
        for comp, alts in subs.items():
            for alt in alts:
                runs.append({"run_id": f"{comp}-as-{alt}", "kind": mode,
                             "changed": comp, "config": {comp: alt}})
    elif mode == "parameter":
        grid = _req(params, "parameter_grid")  # {param: [values]}
        base = params.get("base_config", {})
        if not isinstance(grid, dict) or not grid:
            raise ValidationError("parameter_grid must be {param: [values]}")
        if params.get("full_grid"):
            names = list(grid)
            combos = list(itertools.product(*[grid[k] for k in names]))
            if len(combos) > 4096:
                raise ValidationError("parameter grid too large (>4096 runs)")
            for i, combo in enumerate(combos):
                cfg = dict(zip(names, combo))
                if cfg != {k: base.get(k) for k in names}:
                    runs.append({"run_id": f"grid-{i}", "kind": mode,
                                 "changed": names, "config": cfg})
        else:  # one-at-a-time around the base config
            for name, values in grid.items():
                for v in values:
                    if base.get(name) == v:
                        continue
                    runs.append({"run_id": f"{name}={v}", "kind": mode,
                                 "changed": name, "config": {name: v}})
    else:  # factorial — reuse the experiment-design engine
        from .experiments import factorial_design
        design = factorial_design({"factors": _req(params, "factors")}, ctx)
        if design["run_count"] > 4096:
            raise ValidationError("factorial design too large (>4096 runs)")
        runs = [{"run_id": f"cell-{i}", "kind": "factorial", "config": cfg}
                for i, cfg in enumerate(design["runs"])]
    return {"mode": mode, "runs": runs, "run_count": len(runs),
            "plan_hash": _hash(runs),
            "note": "Plan only — the host agent executes runs and supplies "
                    "measured scores to ablation_analyze."}


def _scores_of(entry, what):
    if isinstance(entry, dict) and entry.get("scores") is not None:
        return _nums(entry["scores"], what)
    if isinstance(entry, dict) and entry.get("score") is not None:
        return [_num(entry["score"], what)]
    if isinstance(entry, list):
        return _nums(entry, what)
    return [_num(entry, what)]


def ablation_analyze(params, ctx):
    full = _scores_of(_req(params, "full"), "full scores")
    variants = _req(params, "variants")
    if not isinstance(variants, list) or not variants:
        raise ValidationError("variants must be a non-empty list")
    alpha = params.get("alpha", 0.05)
    rows = []
    for v in variants:
        name = v.get("name") or v.get("removed") or v.get("run_id")
        if not name:
            raise ValidationError("each variant needs a name")
        scores = _scores_of(v, f"scores for {name}")
        diff = _diff_ci(scores, full, alpha)
        rows.append({"name": name, "n": len(scores),
                     "mean": _mean(scores), "full_mean": _mean(full),
                     "effect_vs_full": diff["difference"],
                     "effect_ci_low": diff["ci_low"],
                     "effect_ci_high": diff["ci_high"],
                     "cohens_d": _cohens_d(scores, full),
                     "percent_change": (100 * diff["difference"]
                                        / abs(_mean(full))
                                        if _mean(full) else None)})
    rows.sort(key=lambda r: r["effect_vs_full"])
    return {"full": _mean_ci(full, alpha), "variants": rows,
            "largest_drop": rows[0]["name"],
            "method": "effect = variant mean - full mean; Welch normal-approx "
                      "CI and Cohen's d when replicates exist (single scores "
                      "give point effects only)"}


def ablation_factorial_analyze(params, ctx):
    results = _req(params, "results")  # [{config:{A:0/1,B:0/1}, score(s)}]
    if not isinstance(results, list) or len(results) < 4:
        raise ValidationError("factorial analysis needs >= 4 result cells")
    cells = {}
    factors = None
    for r in results:
        cfg = r.get("config")
        if not isinstance(cfg, dict) or not cfg:
            raise ValidationError("each result needs a config object")
        if factors is None:
            factors = list(cfg)
        elif set(cfg) != set(factors):
            raise ValidationError("all configs must use the same factors")
        key = tuple(cfg[f] for f in factors)
        cells.setdefault(key, []).extend(_scores_of(r, "cell scores"))
    levels = {}
    for i, f in enumerate(factors):
        lv = sorted({k[i] for k in cells}, key=str)
        if len(lv) != 2:
            raise ValidationError(f"factor {f} must have exactly 2 levels "
                                  f"for main/interaction effects, got {lv}")
        levels[f] = lv
    cell_means = {k: _mean(v) for k, v in cells.items()}

    def mean_where(cond):
        vals = [cell_means[k] for k in cells if cond(k)]
        if not vals:
            raise ValidationError("factorial design is missing cells")
        return _mean(vals)

    main_effects = {}
    for i, f in enumerate(factors):
        lo, hi = levels[f]
        main_effects[f] = (mean_where(lambda k, i=i, hi=hi: k[i] == hi)
                           - mean_where(lambda k, i=i, lo=lo: k[i] == lo))
    interactions = {}
    for (i, fa), (j, fb) in itertools.combinations(enumerate(factors), 2):
        la, lb = levels[fa], levels[fb]
        m = {(x, y): mean_where(lambda k, i=i, j=j, x=x, y=y:
                                k[i] == x and k[j] == y)
             for x in la for y in lb}
        did = (m[(la[1], lb[1])] - m[(la[1], lb[0])]) \
            - (m[(la[0], lb[1])] - m[(la[0], lb[0])])
        interactions[f"{fa}x{fb}"] = {
            "difference_of_differences": did,
            "coded_regression_coefficient": did / 4,
            "cell_means": {f"{fa}={x},{fb}={y}": m[(x, y)]
                           for x in la for y in lb}}
    return {"factors": factors, "levels": levels,
            "cell_means": {str(k): v for k, v in cell_means.items()},
            "main_effects": main_effects, "interactions": interactions,
            "method": "main effect = mean(high)-mean(low) over cells; "
                      "interaction = difference of differences (coded "
                      "coefficient = DiD/4 for +-1 coding)"}


def replication_analyze(params, ctx):
    groups = _req(params, "groups")  # {label: [scores across seeds]} or list
    if isinstance(groups, list):
        groups = {g["label"]: g["scores"] for g in groups}
    if not isinstance(groups, dict) or not groups:
        raise ValidationError("groups must be {label: [scores]}")
    alpha = params.get("alpha", 0.05)
    reference = params.get("reference_value")
    threshold = params.get("threshold")
    rows = []
    for label, raw in groups.items():
        scores = _nums(raw, f"scores for {label}")
        ci = _mean_ci(scores, alpha)
        srt = sorted(scores)
        row = {"label": label, "n_seeds": len(scores), **ci,
               "min": srt[0], "max": srt[-1],
               "median": _quantile(srt, 0.5),
               "iqr": _quantile(srt, 0.75) - _quantile(srt, 0.25),
               "cv": (_sd(scores) / abs(_mean(scores))
                      if _mean(scores) else None)}
        if threshold is not None:
            row["fraction_at_or_above_threshold"] = \
                sum(1 for s in scores if s >= threshold) / len(scores)
        if reference is not None and len(scores) > 1 and _sd(scores) > 0:
            z = (_mean(scores) - _num(reference, "reference_value")) \
                / (_sd(scores) / math.sqrt(len(scores)))
            row["vs_reference"] = {
                "reference": reference, "z": z,
                "p_value_two_sided": _numlib.two_sided_p_from_z(z),
                "log_p_value_two_sided": _numlib.log_two_sided_p_from_z(z),
                "method": "normal approximation (not a t-test)"}
        rows.append(row)
    rows.sort(key=lambda r: -r["mean"])
    return {"groups": rows, "best_label": rows[0]["label"],
            "note": "Multi-seed aggregation; small seed counts make CIs and "
                    "p-values approximate — report n_seeds with any claim."}


def generalization_gap(params, ctx):
    dev = _scores_of(_req(params, "dev"), "dev scores")
    hold = _scores_of(_req(params, "holdout"), "holdout scores")
    direction = params.get("direction", "higher")
    if direction not in ("higher", "lower"):
        raise ValidationError("direction must be higher|lower")
    gap = (_mean(dev) - _mean(hold)) if direction == "higher" \
        else (_mean(hold) - _mean(dev))
    diff = _diff_ci(dev, hold, params.get("alpha", 0.05))
    tol = _num(params.get("tolerance", 0.05), "tolerance")
    rel = gap / abs(_mean(dev)) if _mean(dev) else None
    return {"dev": _mean_ci(dev), "holdout": _mean_ci(hold),
            "generalization_gap": gap, "relative_gap": rel,
            "dev_minus_holdout_ci": diff, "direction": direction,
            "overfit_flag": bool(rel is not None and rel > tol),
            "tolerance": tol,
            "note": "Positive gap = dev better than holdout (overfitting "
                    "signal); flag uses the relative gap vs tolerance."}


# --------------------------------------------------------------------------
# evidence extension
# --------------------------------------------------------------------------

def evidence_graph_audit(params, ctx):
    claims = _req(params, "claims")
    evidence = params.get("evidence", [])
    if not isinstance(claims, list) or not claims:
        raise ValidationError("claims must be a non-empty list")
    claim_ids = set()
    for c in claims:
        if not isinstance(c, dict) or not c.get("id"):
            raise ValidationError("each claim needs an id")
        claim_ids.add(c["id"])
    by_claim = defaultdict(list)
    orphans = []
    for e in evidence:
        if e.get("stance") not in ("supports", "contradicts", "qualifies"):
            raise ValidationError("evidence stance must be "
                                  "supports|contradicts|qualifies")
        if e.get("claim_id") not in claim_ids:
            orphans.append(e.get("id"))
        else:
            by_claim[e["claim_id"]].append(e)
    unsupported, contradicted, retracted_supported, only_contradicted = \
        [], [], [], []
    for c in claims:
        evs = by_claim.get(c["id"], [])
        sup = sum(1 for e in evs if e["stance"] == "supports")
        con = sum(1 for e in evs if e["stance"] == "contradicts")
        if sup == 0 and con == 0:
            unsupported.append(c["id"])
        if sup and con:
            contradicted.append({"claim_id": c["id"], "supporting": sup,
                                 "contradicting": con})
        if con and not sup:
            only_contradicted.append(c["id"])
        if c.get("retracted") and sup:
            retracted_supported.append(c["id"])
    # claim->claim support cycles (supports_claim_id edges)
    graph = defaultdict(list)
    for c in claims:
        for target in c.get("supports_claim_ids", []):
            if target in claim_ids:
                graph[c["id"]].append(target)
    cycles, state = [], {}

    def visit(node, stack):
        state[node] = 1
        for nxt in graph.get(node, []):
            if state.get(nxt) == 1:
                cycles.append(stack[stack.index(nxt):] + [nxt]
                              if nxt in stack else [node, nxt])
            elif state.get(nxt, 0) == 0:
                visit(nxt, stack + [nxt])
        state[node] = 2

    for cid in claim_ids:
        if state.get(cid, 0) == 0:
            visit(cid, [cid])
    return {"claim_count": len(claims), "evidence_count": len(evidence),
            "unsupported_claims": unsupported,
            "claims_with_contradictory_evidence": contradicted,
            "only_contradicted_claims": only_contradicted,
            "retracted_claims_still_supported": retracted_supported,
            "orphan_evidence": orphans,
            "support_cycles": cycles,
            "healthy": not (unsupported or contradicted
                            or retracted_supported or orphans or cycles),
            "note": "Structural audit of the supplied graph; it does not "
                    "judge whether evidence is actually sound. Complements "
                    "sia.evidence.claim_report / sia.contradiction.scan."}


_DESIGN_HIERARCHY = {
    "meta_analysis": 7, "systematic_review": 7, "rct": 6,
    "randomized_experiment": 6, "quasi_experiment": 5, "cohort": 4,
    "case_control": 4, "cross_sectional": 3, "benchmark": 3,
    "case_study": 2, "expert_opinion": 1, "anecdote": 1,
}


def evidence_quality_score(params, ctx):
    items = _req(params, "evidence")
    if not isinstance(items, list) or not items:
        raise ValidationError("evidence must be a non-empty list")
    rows = []
    for e in items:
        design = e.get("design")
        if design not in _DESIGN_HIERARCHY:
            raise ValidationError(
                f"unknown design '{design}'; known: {sorted(_DESIGN_HIERARCHY)}")
        base = _DESIGN_HIERARCHY[design] / 7
        adjustments = {}
        n = e.get("sample_size")
        if n is not None:
            adjustments["sample_size"] = min(0.1, 0.02 * math.log10(max(1, n)))
        if e.get("preregistered"):
            adjustments["preregistered"] = 0.05
        if e.get("replicated"):
            adjustments["replicated"] = 0.05
        if e.get("peer_reviewed"):
            adjustments["peer_reviewed"] = 0.03
        lims = e.get("limitations") or []
        if lims:
            adjustments["limitations"] = -0.02 * min(5, len(lims))
        score = max(0.0, min(1.0, base + sum(adjustments.values())))
        rows.append({"id": e.get("id"), "design": design,
                     "hierarchy_level": _DESIGN_HIERARCHY[design],
                     "base": base, "adjustments": adjustments,
                     "quality_score": score})
    rows.sort(key=lambda r: -r["quality_score"])
    return {"evidence": rows,
            "mean_quality": _mean([r["quality_score"] for r in rows]),
            "method": "design hierarchy (meta-analysis 7 ... anecdote 1)/7 "
                      "plus transparent adjustments, clamped to [0,1]",
            "note": "A transparent scoring rubric, not a truth measure; the "
                    "host agent supplies design metadata honestly."}


_DOI_RE = re.compile(r"^10\.\d{4,9}/[^\s]+$")


def citation_validate(params, ctx):
    citations = _req(params, "citations")
    if not isinstance(citations, list) or not citations:
        raise ValidationError("citations must be a non-empty list")
    current_year = int(params.get("current_year", time.localtime().tm_year))
    rows = []
    for c in citations:
        if isinstance(c, str):
            c = {"text": c}
        problems, warnings = [], []
        doi = c.get("doi")
        if doi:
            clean = doi.replace("https://doi.org/", "").replace("doi:", "").strip()
            if not _DOI_RE.match(clean):
                problems.append(f"malformed DOI: {doi}")
        elif c.get("text") and "10." in c["text"]:
            found = re.findall(r"10\.\d{4,9}/[^\s,;]+", c["text"])
            if not found:
                warnings.append("text mentions 10. but no well-formed DOI found")
        else:
            warnings.append("no DOI supplied (offline check cannot verify)")
        year = c.get("year")
        if year is not None:
            if not isinstance(year, int) or not 1500 <= year <= current_year + 1:
                problems.append(f"implausible year: {year}")
        for field in ("authors", "title"):
            if field in c and not c[field]:
                problems.append(f"empty {field}")
        url = c.get("url")
        if url and not re.match(r"^https?://[^\s/]+\.[^\s/]+", url):
            problems.append(f"malformed URL: {url}")
        rows.append({"id": c.get("id"), "problems": problems,
                     "warnings": warnings,
                     "format_ok": not problems})
    return {"citations": rows,
            "all_format_ok": all(r["format_ok"] for r in rows),
            "note": "Offline format validation only. A well-formed DOI is "
                    "not proof the citation exists or supports the claim; "
                    "use sia.fact.verify_doi with network permission."}


def claim_version(params, ctx):
    state = _state(params, "state", {"claims": {}})
    claims = state.setdefault("claims", {})
    claim_id = _req(params, "claim_id")
    text = _req(params, "text")
    if params.get("classification") is not None:
        from .research import KnowledgeStore
        if params["classification"] not in KnowledgeStore.CLAIM_CLASSES:
            raise ValidationError(
                f"classification must be one of {KnowledgeStore.CLAIM_CLASSES}")
    history = claims.setdefault(claim_id, {"versions": []})
    versions = history["versions"]
    previous = versions[-1] if versions else None
    entry = {"version": len(versions) + 1, "text": text,
             "classification": params.get("classification"),
             "retracted": bool(params.get("retracted", False)),
             "reason": params.get("reason", ""),
             "timestamp": params.get("timestamp", time.time()),
             "text_hash": _hash(text)}
    versions.append(entry)
    diff = None
    if previous:
        diff = {"similarity": difflib.SequenceMatcher(
                    None, previous["text"], text).ratio(),
                "changed": previous["text"] != text,
                "previous_version": previous["version"]}
    return {"state": state, "claim_id": claim_id, "current": entry,
            "version_count": len(versions), "diff_vs_previous": diff,
            "note": "Versions are append-only; retraction is a new version "
                    "flagged retracted, never a silent edit."}


# --------------------------------------------------------------------------
# post-hoc analysis (every output labelled exploratory/confirmatory)
# --------------------------------------------------------------------------

def _records(params, fields):
    records = _req(params, "records")
    if not isinstance(records, list) or not records:
        raise ValidationError("records must be a non-empty list")
    for r in records:
        if not isinstance(r, dict):
            raise ValidationError("each record must be an object")
        for f in fields:
            if f not in r:
                raise ValidationError(f"record missing field '{f}'")
    return records


def posthoc_error_analysis(params, ctx):
    records = _records(params, ("y_true", "y_pred"))
    errors = []
    for i, r in enumerate(records):
        yt, yp = _num(r["y_true"], "y_true"), _num(r["y_pred"], "y_pred")
        errors.append({"id": r.get("id", i), "group": r.get("group"),
                       "error": yp - yt, "abs_error": abs(yp - yt),
                       "y_true": yt, "y_pred": yp})
    abs_errs = [e["abs_error"] for e in errors]
    by_group = {}
    for e in errors:
        if e["group"] is not None:
            by_group.setdefault(str(e["group"]), []).append(e)
    group_rows = [{"group": g, "n": len(es),
                   "mae": _mean([e["abs_error"] for e in es]),
                   "bias": _mean([e["error"] for e in es])}
                  for g, es in sorted(by_group.items())]
    worst = sorted(errors, key=lambda e: -e["abs_error"])[:int(params.get("top_k", 5))]
    med = _quantile(sorted(abs_errs), 0.5)
    failure_modes = {
        "large_errors_over_3x_median_abs": sum(1 for a in abs_errs if a > 3 * med),
        "over_predictions": sum(1 for e in errors if e["error"] > 0),
        "under_predictions": sum(1 for e in errors if e["error"] < 0),
        "exact": sum(1 for e in errors if e["error"] == 0)}
    return {**_label(params), "n": len(errors),
            "mae": _mean(abs_errs),
            "rmse": math.sqrt(_mean([e["error"] ** 2 for e in errors])),
            "bias": _mean([e["error"] for e in errors]),
            "median_abs_error": med, "worst_records": worst,
            "by_group": group_rows, "failure_modes": failure_modes}


def posthoc_outliers(params, ctx):
    if params.get("records"):
        records = _records(params, ("value",))
        items = [{"id": r.get("id", i), "value": _num(r["value"], "value"),
                  "context": {k: v for k, v in r.items()
                              if k not in ("id", "value")}}
                 for i, r in enumerate(records)]
    else:
        items = [{"id": i, "value": v, "context": {}}
                 for i, v in enumerate(_nums(_req(params, "values"), "values",
                                             min_len=4))]
    if len(items) < 4:
        raise ValidationError("outlier analysis needs >= 4 values")
    values = [it["value"] for it in items]
    srt = sorted(values)
    q1, q3 = _quantile(srt, 0.25), _quantile(srt, 0.75)
    iqr = q3 - q1
    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    m, sd = _mean(values), _sd(values)
    med = _quantile(srt, 0.5)
    mad = _quantile(sorted(abs(v - med) for v in values), 0.5)
    z_thresh = _num(params.get("z_threshold", 3.0), "z_threshold")
    rows = []
    for it in items:
        v = it["value"]
        z = (v - m) / sd if sd else 0.0
        mod_z = 0.6745 * (v - med) / mad if mad else 0.0
        flags = []
        if v < lo or v > hi:
            flags.append("iqr_fence")
        if abs(z) > z_thresh:
            flags.append("zscore")
        if abs(mod_z) > 3.5:
            flags.append("modified_zscore_mad")
        if flags:
            rows.append({**it, "zscore": z, "modified_zscore": mod_z,
                         "flags": flags})
    return {**_label(params), "n": len(values), "q1": q1, "q3": q3,
            "iqr": iqr, "fences": [lo, hi], "mean": m, "sd": sd,
            "median": med, "mad": mad, "outliers": rows,
            "note": "Flagged for investigation with context; outliers are "
                    "not automatically errors and must not be silently dropped."}


def posthoc_subgroup(params, ctx):
    group_field = params.get("group_field", "group")
    value_field = params.get("value_field", "value")
    records = _records(params, (group_field, value_field))
    groups = defaultdict(list)
    for r in records:
        groups[str(r[group_field])].append(_num(r[value_field], value_field))
    overall = [v for vs in groups.values() for v in vs]
    alpha = params.get("alpha", 0.05)
    rows = []
    for g, vs in sorted(groups.items()):
        ci = _mean_ci(vs, alpha)
        rows.append({"group": g, **ci,
                     "difference_vs_overall": _mean(vs) - _mean(overall),
                     "small_n_warning": len(vs) < 10})
    return {**_label(params), "overall": _mean_ci(overall, alpha),
            "subgroups": rows, "subgroup_count": len(rows),
            "bonferroni_alpha": alpha / max(1, len(rows)),
            "note": "Subgroup differences invite multiple-comparison false "
                    "positives; use the Bonferroni alpha and small-n warnings."}


def posthoc_residuals(params, ctx):
    if params.get("residuals") is not None:
        residuals = _nums(params["residuals"], "residuals", min_len=3)
        preds = None
    else:
        yt = _nums(_req(params, "y_true"), "y_true", min_len=3)
        preds = _nums(_req(params, "y_pred"), "y_pred", min_len=3)
        if len(yt) != len(preds):
            raise ValidationError("y_true/y_pred length mismatch")
        residuals = [p - t for p, t in zip(preds, yt)]
    m, sd = _mean(residuals), _sd(residuals)
    skew = (_mean([(r - m) ** 3 for r in residuals]) / sd ** 3) if sd else 0.0
    kurt = (_mean([(r - m) ** 4 for r in residuals]) / sd ** 4 - 3) if sd else 0.0
    out = {**_label(params), "n": len(residuals), "bias": m, "sd": sd,
           "mae": _mean([abs(r) for r in residuals]),
           "rmse": math.sqrt(_mean([r * r for r in residuals])),
           "skewness": skew, "excess_kurtosis": kurt,
           "fraction_positive": sum(1 for r in residuals if r > 0)
           / len(residuals)}
    if preds is not None and _sd(preds) > 0 and sd > 0:
        out["residual_vs_predicted_correlation"] = _pearson(residuals, preds)
        order = sorted(range(len(preds)), key=lambda i: preds[i])
        half = len(order) // 2
        low = [residuals[i] for i in order[:half]]
        high = [residuals[i] for i in order[half:]]
        out["heteroscedasticity"] = {
            "low_prediction_residual_sd": _sd(low),
            "high_prediction_residual_sd": _sd(high),
            "sd_ratio_high_over_low": (_sd(high) / _sd(low)
                                       if _sd(low) else None)}
    return out


def posthoc_robustness(params, ctx):
    conditions = _req(params, "conditions")  # [{name, scores}] first = base
    if not isinstance(conditions, list) or len(conditions) < 2:
        raise ValidationError("conditions needs >= 2 entries (base first)")
    direction = params.get("direction", "higher")
    rows = []
    for c in conditions:
        scores = _scores_of(c, f"scores for {c.get('name')}")
        rows.append({"name": c.get("name"), "n": len(scores),
                     "mean": _mean(scores), "sd": _sd(scores),
                     "min": min(scores), "max": max(scores)})
    base = rows[0]["mean"]
    for r in rows:
        r["degradation_vs_base"] = (base - r["mean"]) if direction == "higher" \
            else (r["mean"] - base)
    means = [r["mean"] for r in rows]
    worst = min(rows, key=lambda r: r["mean"]) if direction == "higher" \
        else max(rows, key=lambda r: r["mean"])
    threshold = params.get("threshold")
    out = {**_label(params), "conditions": rows, "base": rows[0]["name"],
           "worst_condition": worst["name"],
           "max_degradation": max(r["degradation_vs_base"] for r in rows),
           "mean_of_condition_means": _mean(means),
           "stability_cv": (_sd(means) / abs(_mean(means))
                            if _mean(means) else None),
           "direction": direction}
    if threshold is not None:
        ok = [r for r in rows
              if (r["mean"] >= threshold if direction == "higher"
                  else r["mean"] <= threshold)]
        out["fraction_conditions_passing_threshold"] = len(ok) / len(rows)
    return out


# --------------------------------------------------------------------------
# campaign management (bookkeeping over the orchestrator DAG)
# --------------------------------------------------------------------------

def _campaign_state(params):
    state = _state(params, "state", {"campaign": None, "experiments": {},
                                     "budget_usage": []})
    state.setdefault("experiments", {})
    state.setdefault("budget_usage", [])
    return state


def _validate_campaign_manifest(manifest):
    issues = []
    if not isinstance(manifest, dict):
        raise ValidationError("'manifest' must be an object")
    for key in ("name", "objective", "experiments"):
        if not manifest.get(key):
            issues.append(f"missing or empty '{key}'")
    experiments = manifest.get("experiments") or []
    ids = set()
    if isinstance(experiments, list):
        for e in experiments:
            if not isinstance(e, dict) or not e.get("id"):
                issues.append("each experiment needs an id")
                continue
            if e["id"] in ids:
                issues.append(f"duplicate experiment id '{e['id']}'")
            ids.add(e["id"])
        for e in experiments:
            for dep in e.get("depends_on", []):
                if dep not in ids:
                    issues.append(f"experiment {e['id']} depends on unknown {dep}")
        if not issues and experiments:
            # Reuse the orchestrator DAG for cycle validation.
            from .orchestrator import ExecutionGraph
            graph = ExecutionGraph(name=manifest.get("name", "campaign"))
            for e in experiments:
                graph.add_node(e["id"], e.get("tool", "host-agent"),
                               e.get("params", {}), e.get("depends_on", []))
            try:
                graph._validate()
            except ValidationError as exc:
                issues.append(exc.message)
    budget = manifest.get("budget") or {}
    if isinstance(budget, dict):
        for k, v in budget.items():
            if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0:
                issues.append(f"budget.{k} must be a non-negative number")
    else:
        issues.append("'budget' must be an object of numeric limits")
    return issues


def campaign_manifest(params, ctx):
    manifest = _req(params, "manifest")
    issues = _validate_campaign_manifest(manifest)
    if params.get("validate_only"):
        return {"valid": not issues, "issues": issues,
                "manifest_hash": _hash(manifest)}
    if issues:
        raise ValidationError("campaign manifest is invalid",
                              details={"issues": issues})
    digest = _hash(manifest)
    record = {**copy.deepcopy(manifest),
              "campaign_id": manifest.get("id") or f"campaign-{digest[:12]}",
              "manifest_hash": digest}
    state = {"campaign": record,
             "experiments": {e["id"]: {"id": e["id"], "status": "planned",
                                       "depends_on": e.get("depends_on", []),
                                       "tool": e.get("tool"),
                                       "retries": 0, "result": None,
                                       "partial_result": None}
                             for e in manifest["experiments"]},
             "budget_usage": []}
    return {"state": state, "campaign_id": record["campaign_id"],
            "manifest_hash": digest, "experiment_count": len(state["experiments"]),
            "note": "Manifest + registry state. Execution stays with the "
                    "host agent / sia.orchestrator DAG; this tool bookkeeps."}


def campaign_experiment_record(params, ctx):
    state = _campaign_state(params)
    exp_id = _req(params, "experiment_id")
    status = _req(params, "status")
    if status not in ("planned", "running", "completed", "failed", "skipped"):
        raise ValidationError("status must be planned|running|completed|"
                              "failed|skipped")
    experiments = state["experiments"]
    if exp_id not in experiments:
        if not params.get("create"):
            raise ValidationError(f"unknown experiment '{exp_id}' "
                                  "(pass create=true to add it)")
        experiments[exp_id] = {"id": exp_id, "status": "planned",
                               "depends_on": params.get("depends_on", []),
                               "tool": params.get("tool"), "retries": 0,
                               "result": None, "partial_result": None}
    entry = experiments[exp_id]
    entry["status"] = status
    if params.get("result") is not None:
        entry["result"] = params["result"]
    if params.get("partial_result") is not None:
        entry["partial_result"] = params["partial_result"]
    if params.get("duration_s") is not None:
        entry["duration_s"] = _num(params["duration_s"], "duration_s")
    if params.get("error") is not None:
        entry["error"] = params["error"]
    entry["updated_at"] = params.get("timestamp", time.time())
    return {"state": state, "experiment": entry}


def _budget_report(state):
    budget = (state.get("campaign") or {}).get("budget") or {}
    totals = defaultdict(float)
    for u in state.get("budget_usage", []):
        for k, v in u.get("usage", {}).items():
            totals[k] += float(v)
    rows, exceeded, warnings = {}, [], []
    for k, limit in budget.items():
        used = totals.get(k, 0.0)
        frac = used / limit if limit else (1.0 if used else 0.0)
        rows[k] = {"limit": limit, "used": used, "remaining": limit - used,
                   "fraction_used": frac, "exceeded": used > limit}
        if used > limit:
            exceeded.append(k)
        elif frac >= 0.8:
            warnings.append(k)
    for k, used in totals.items():
        if k not in rows:
            rows[k] = {"limit": None, "used": used, "remaining": None,
                       "fraction_used": None, "exceeded": False}
    return {"budgets": rows, "exceeded": exceeded, "warnings_80pct": warnings,
            "can_proceed": not exceeded}


def campaign_budget(params, ctx):
    state = _campaign_state(params)
    usage = params.get("usage")
    if usage is not None:
        if not isinstance(usage, dict) or not usage:
            raise ValidationError("usage must be a non-empty object")
        clean = {k: _num(v, f"usage.{k}") for k, v in usage.items()}
        if any(v < 0 for v in clean.values()):
            raise ValidationError("usage values must be >= 0")
        entry = {"usage": clean, "experiment_id": params.get("experiment_id"),
                 "timestamp": params.get("timestamp", time.time())}
        state["budget_usage"].append(entry)
        report = _budget_report(state)
        if params.get("enforce") and report["exceeded"]:
            state["budget_usage"].pop()
            raise ValidationError(
                f"budget exceeded for {report['exceeded']}; usage not recorded "
                "(enforce=true)", details={"budget": report})
    return {"state": state, "budget": _budget_report(state),
            "usage_entries": len(state["budget_usage"])}


def campaign_progress(params, ctx):
    state = _campaign_state(params)
    experiments = state["experiments"]
    counts = Counter(e.get("status", "planned") for e in experiments.values())
    total = len(experiments)
    done = counts.get("completed", 0) + counts.get("skipped", 0)
    durations = [e["duration_s"] for e in experiments.values()
                 if e.get("duration_s") is not None]
    remaining = total - done
    eta = (_mean(durations) * remaining) if durations and remaining else None
    failed = [eid for eid, e in experiments.items()
              if e.get("status") == "failed"]
    ready = [eid for eid, e in experiments.items()
             if e.get("status") == "planned"
             and all(experiments.get(d, {}).get("status") == "completed"
                     for d in e.get("depends_on", []))]
    return {"campaign_id": (state.get("campaign") or {}).get("campaign_id"),
            "total_experiments": total, "status_counts": dict(counts),
            "completion_fraction": done / total if total else 0.0,
            "failed_experiments": failed, "ready_to_run": ready,
            "budget": _budget_report(state),
            "eta_seconds_estimate": eta,
            "eta_note": "Mean completed duration x remaining; an estimate, "
                        "not a commitment." if eta is not None else None}


def _workspace_of(ctx):
    return getattr(ctx, "workspace", None) or \
        getattr(getattr(ctx, "lab", None), "workspace", None)


def campaign_checkpoint(params, ctx):
    action = params.get("action", "checkpoint")
    if action == "checkpoint":
        state = _campaign_state(params)
        payload = {"format": "sia-campaign-checkpoint/1", "state": state,
                   "checkpointed_at": params.get("timestamp", time.time())}
        payload["state_hash"] = _hash(state)
        out = {"checkpoint": payload, "state_hash": payload["state_hash"],
               "saved_to_workspace": False}
        ws = _workspace_of(ctx)
        if params.get("save_to_workspace"):
            if ws is None:
                raise ValidationError("save_to_workspace requested but no "
                                      "workspace is attached")
            cid = (state.get("campaign") or {}).get("campaign_id", "campaign")
            name = params.get("filename") or f"{cid}-checkpoint.json"
            if "/" in name or "\\" in name or name.startswith("."):
                raise ValidationError("filename must be a plain filename")
            dest = os.path.join(ws.path, name)
            with open(dest, "w") as fh:
                json.dump(payload, fh, indent=2, default=str)
            if hasattr(ws, "record_provenance"):
                ws.record_provenance("campaign.checkpoint",
                                     {"file": name,
                                      "state_hash": payload["state_hash"]})
                ws.save()
            out.update({"saved_to_workspace": True, "path": dest,
                        "filename": name})
        return out
    if action == "resume":
        payload = params.get("checkpoint")
        if payload is None and params.get("filename"):
            ws = _workspace_of(ctx)
            if ws is None:
                raise ValidationError("filename resume needs an attached workspace")
            name = params["filename"]
            if "/" in name or "\\" in name or name.startswith("."):
                raise ValidationError("filename must be a plain filename")
            with open(os.path.join(ws.path, name)) as fh:
                payload = json.load(fh)
        if not isinstance(payload, dict) or "state" not in payload:
            raise ValidationError("resume needs a checkpoint object or filename")
        state = payload["state"]
        if payload.get("state_hash") and _hash(state) != payload["state_hash"]:
            raise ValidationError("checkpoint state hash mismatch: the "
                                  "checkpoint was modified")
        experiments = state.get("experiments", {})
        pending = [eid for eid, e in experiments.items()
                   if e.get("status") not in ("completed", "skipped")]
        partials = {eid: e["partial_result"] for eid, e in experiments.items()
                    if e.get("partial_result") is not None}
        return {"state": state, "pending_experiments": pending,
                "preserved_partial_results": partials,
                "progress": campaign_progress({"state": state}, ctx)}
    raise ValidationError("action must be checkpoint|resume")


def campaign_failure_recovery(params, ctx):
    state = _campaign_state(params)
    exp_id = _req(params, "experiment_id")
    experiments = state["experiments"]
    if exp_id not in experiments:
        raise ValidationError(f"unknown experiment '{exp_id}'")
    entry = experiments[exp_id]
    max_retries = int(params.get("max_retries", 2))
    entry["status"] = "failed"
    entry["error"] = params.get("error", entry.get("error"))
    if params.get("partial_result") is not None:
        entry["partial_result"] = params["partial_result"]
    entry["retries"] = int(entry.get("retries", 0)) + 1
    retryable = entry["retries"] <= max_retries
    if retryable and params.get("reset_to_planned", True):
        entry["status"] = "planned"
    return {"state": state, "experiment": entry,
            "partial_result_preserved": entry.get("partial_result") is not None,
            "retryable": retryable, "max_retries": max_retries,
            "next_action": ("retry" if retryable else
                            "escalate to host agent (retries exhausted)"),
            "note": "Bookkeeping only: partial results are preserved and "
                    "nothing is re-run automatically."}


# --------------------------------------------------------------------------
# inspector
# --------------------------------------------------------------------------

def inspector_inspect(params, ctx):
    summary = {"inspected_at": params.get("timestamp", time.time()),
               "warnings": []}
    ws = _workspace_of(ctx)
    if ws is not None and params.get("include_workspace", True):
        knowledge = getattr(ws, "knowledge", None)
        summary["workspace"] = {
            "id": getattr(ws, "id", None), "name": getattr(ws, "name", None),
            "objectives": getattr(ws, "objectives", []),
            "artifacts": sorted(getattr(ws, "artifacts", {})),
            "artifact_count": len(getattr(ws, "artifacts", {})),
            "provenance_records": len(getattr(ws, "provenance", [])),
            "knowledge": {
                "claims": len(getattr(knowledge, "claims", {})),
                "evidence": len(getattr(knowledge, "evidence", {})),
                "hypotheses": len(getattr(knowledge, "hypotheses", {})),
                "nodes": len(getattr(knowledge, "nodes", {}))}}
        if params.get("verify_artifacts") and hasattr(ws, "verify_artifacts"):
            check = ws.verify_artifacts()
            summary["workspace"]["artifacts_intact"] = check["all_ok"]
            if not check["all_ok"]:
                summary["warnings"].append("workspace artifact integrity failure")
    if params.get("campaign_state") is not None:
        progress = campaign_progress(
            {"state": params["campaign_state"]}, ctx)
        summary["campaign"] = progress
        if progress["failed_experiments"]:
            summary["warnings"].append(
                f"failed experiments: {progress['failed_experiments']}")
        if progress["budget"]["exceeded"]:
            summary["warnings"].append(
                f"budget exceeded: {progress['budget']['exceeded']}")
    if params.get("candidates") is not None or params.get("state") is not None:
        try:
            summary["discovery"] = candidate_tree(params, ctx)
        except ValidationError:
            if params.get("candidates"):
                raise
    if params.get("access_log") is not None:
        summary["sealed_access_audit"] = _access_audit(params["access_log"])
        if not summary["sealed_access_audit"]["holdout_clean"]:
            summary["warnings"].append(
                "final split accessed during dev phase")
    if params.get("claims") is not None:
        audit = evidence_graph_audit(
            {"claims": params["claims"],
             "evidence": params.get("evidence", [])}, ctx)
        summary["evidence_audit"] = audit
        if audit["unsupported_claims"]:
            summary["warnings"].append(
                f"unsupported claims: {audit['unsupported_claims']}")
    if params.get("extra") is not None:
        summary["extra"] = params["extra"]
    summary["healthy"] = not summary["warnings"]
    return {"inspection": summary}


def _html_value(value, depth=0):
    esc = _html.escape
    if isinstance(value, dict):
        if not value:
            return "<em>empty</em>"
        rows = "".join(
            f"<tr><th>{esc(str(k))}</th><td>{_html_value(v, depth + 1)}</td></tr>"
            for k, v in value.items())
        return f"<table>{rows}</table>"
    if isinstance(value, list):
        if not value:
            return "<em>empty</em>"
        if all(isinstance(v, dict) for v in value) and depth < 3:
            keys = []
            for v in value:
                for k in v:
                    if k not in keys:
                        keys.append(k)
            head = "".join(f"<th>{esc(str(k))}</th>" for k in keys)
            body = "".join(
                "<tr>" + "".join(
                    f"<td>{_html_value(v.get(k), depth + 1)}</td>"
                    for k in keys) + "</tr>" for v in value)
            return f"<table><tr>{head}</tr>{body}</table>"
        items = "".join(f"<li>{_html_value(v, depth + 1)}</li>" for v in value)
        return f"<ul>{items}</ul>"
    if value is None:
        return "<em>none</em>"
    return esc(str(value))


def inspector_html_report(params, ctx):
    title = params.get("title", "Sia run inspection")
    data = params.get("inspection")
    if data is None:
        data = inspector_inspect(params, ctx)["inspection"]
    sections = "".join(
        f"<section><h2>{_html.escape(str(k))}</h2>{_html_value(v)}</section>"
        for k, v in data.items())
    doc = ("<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
           f"<title>{_html.escape(str(title))}</title>"
           "<style>body{font-family:system-ui,sans-serif;margin:2rem;"
           "max-width:60rem}table{border-collapse:collapse;margin:.5rem 0}"
           "th,td{border:1px solid #999;padding:.3rem .6rem;text-align:left;"
           "vertical-align:top}h1{font-size:1.4rem}h2{font-size:1.1rem}"
           "</style></head><body>"
           f"<h1>{_html.escape(str(title))}</h1>{sections}"
           "<footer><p>Generated by the Sia inspector instrument. "
           "Static report; no server required.</p></footer>"
           "</body></html>")
    out = {"html": doc, "bytes": len(doc.encode()),
           "sha256": hashlib.sha256(doc.encode()).hexdigest(),
           "saved_to_workspace": False}
    if params.get("save_to_workspace"):
        ws = _workspace_of(ctx)
        if ws is None:
            raise ValidationError("save_to_workspace requested but no "
                                  "workspace is attached")
        name = params.get("filename", "sia-inspection.html")
        if "/" in name or "\\" in name or name.startswith("."):
            raise ValidationError("filename must be a plain filename")
        dest = os.path.join(ws.path, name)
        with open(dest, "w") as fh:
            fh.write(doc)
        if hasattr(ws, "record_provenance"):
            ws.record_provenance("inspector.html_report",
                                 {"file": name, "sha256": out["sha256"]})
            ws.save()
        out.update({"saved_to_workspace": True, "path": dest,
                    "filename": name})
    return out


# --------------------------------------------------------------------------
# registration
# --------------------------------------------------------------------------

_NEW_ENGINES = [
    ("research_task", "Research Task Engine", "discovery",
     "Research-task contracts (objective, hypotheses, protocol, rubric, "
     "baselines, budgets, ethics) with schema validation and hashing."),
    ("evaluator", "Evaluator Engine", "validation",
     "Immutable evaluator definitions, determinism replay, adversarial "
     "cases, baseline execution records and paired-bootstrap comparison."),
    ("sealed_evaluation", "Sealed Evaluation Engine", "validation",
     "Seal evaluator+dataset by hash, dev/final holdout isolation with "
     "access logs, tamper detection and sealed final evaluation."),
    ("ablation", "Ablation & Replication Engine", "experiments",
     "Ablation plans (removal/substitution/parameter/feature/factorial), "
     "effect/interaction analysis, multi-seed replication, generalization gap."),
    ("campaign", "Campaign Engine", "experiments",
     "Campaign manifests over the orchestrator DAG, experiment registry, "
     "budget tracking/enforcement, checkpoint/resume and failure recovery."),
    ("inspector", "Inspector Engine", "infrastructure",
     "Machine-readable run inspection and static local HTML reports."),
]

# Existing catalog engines this track extends (added only if absent, so the
# module also works on a bare registry without inflating the engine count).
_EXISTING_ENGINES = [
    ("research_discovery", "Research Discovery Engine", "discovery",
     "Discovery and investigation instruments."),
    ("evidence", "Evidence Engine", "knowledge",
     "Claim-evidence linking, audit and quality scoring."),
    ("statistics", "Statistics Engine", "mathematics",
     "Descriptive statistics and post-hoc analysis."),
]


def register(reg, T, types):
    """Register Track C tools. ``types`` maps S/I/N/B/A/O to schema fragments
    (dict or object with those attributes)."""
    def frag(name):
        return types[name] if isinstance(types, dict) else getattr(types, name)
    S, I, N, B, A, O = (frag(k) for k in "SINBAO")

    for eid, name, cat, purpose in _NEW_ENGINES + _EXISTING_ENGINES:
        if eid not in reg.engines:
            reg.add_engine(EngineSpec(id=eid, name=name, category=cat,
                                      purpose=purpose))

    stateless = ["Stateless: pass state objects in, receive updated state out"]
    agent = "Host agent supplies hypotheses/decisions; no autonomous pipeline"

    # --- research task contract ---
    T("sia.task.validate", "research_task",
      "Validate a research-task contract and hash it", task_validate,
      {"task": O}, ["task"], limitations=[agent],
      basis="prior-autonomous-system-style task drafting as an agent-controlled contract")
    T("sia.task.register", "research_task",
      "Register an immutable, hashed research-task contract", task_register,
      {"task": O, "registered_at": N}, ["task"], limitations=[agent])
    T("sia.task.rubric_score", "research_task",
      "Weighted rubric scoring; evidence links required per score",
      rubric_score,
      {"rubric": A, "scores": O, "allow_missing": B}, ["rubric", "scores"],
      basis="Weighted criteria with per-score evidence requirement")

    # --- evaluator infrastructure ---
    T("sia.evaluator.register", "evaluator",
      "Register an immutable evaluator definition (content hash)",
      evaluator_register, {"evaluator": O}, ["evaluator"],
      limitations=["Registered metric functions only; no arbitrary code"])
    T("sia.evaluator.validate", "evaluator",
      "Determinism replay + deliberately-invalid adversarial cases",
      evaluator_validate,
      {"evaluator": O, "sample": O, "adversarial_cases": A}, ["evaluator"],
      basis="Repeated computation determinism check; adversarial rejection")
    T("sia.evaluator.evaluate", "evaluator",
      "Score predictions with a registered evaluator", evaluator_evaluate,
      {"evaluator": O, "predictions": A, "targets": A, "label": S},
      ["evaluator", "predictions"])
    T("sia.evaluator.baseline_compare", "evaluator",
      "Baseline execution record + candidate comparison (paired bootstrap)",
      evaluator_baseline_compare,
      {"evaluator": O, "predictions": A, "baseline_predictions": A,
       "targets": A, "baseline_label": S, "bootstrap": B, "seed": I,
       "n_boot": I, "alpha": N},
      ["evaluator", "predictions", "baseline_predictions"],
      basis="Paired percentile bootstrap over items")

    # --- sealed evaluation ---
    T("sia.sealed.seal", "sealed_evaluation",
      "Seal evaluator+dataset (hashes + manifest + split)", sealed_seal,
      {"evaluator": O, "dataset": O, "split": O, "seal_id": S,
       "sealed_at": N}, ["evaluator", "dataset"],
      limitations=["Hashing makes tampering detectable; it cannot stop a "
                   "host agent reading data it already holds"])
    T("sia.sealed.split_register", "sealed_evaluation",
      "Register dev/final split (disjointness enforced)",
      sealed_split_register,
      {"state": O, "name": S, "dev_ids": A, "final_ids": A, "replace": B},
      ["name"], limitations=stateless)
    T("sia.sealed.access_record", "sealed_evaluation",
      "Record split access and audit holdout isolation",
      sealed_access_record,
      {"state": O, "split": S, "phase": S, "actor": S, "purpose": S,
       "timestamp": N}, ["split", "phase"], limitations=stateless)
    T("sia.sealed.verify", "sealed_evaluation",
      "Verify sealed hashes; detect tampering", sealed_verify,
      {"manifest": O, "evaluator": O, "dataset": O},
      ["manifest", "evaluator", "dataset"])
    T("sia.sealed.final_evaluate", "sealed_evaluation",
      "Sealed final evaluation; refuses on tamper or dev-phase holdout access",
      sealed_final_evaluate,
      {"manifest": O, "evaluator": O, "dataset": O, "predictions": A,
       "prediction_runs": A, "targets": A, "baseline_predictions": A,
       "state": O, "access_log": A, "seed": I, "n_boot": I, "alpha": N},
      ["manifest", "evaluator", "dataset"],
      basis="Repeated evaluation summary + paired bootstrap vs baseline")
    T("sia.sealed.uncertainty", "sealed_evaluation",
      "Evaluation uncertainty (bootstrap CI + repeated-run spread)",
      sealed_uncertainty,
      {"evaluator": O, "predictions": A, "targets": A,
       "prediction_runs": A, "seed": I, "n_boot": I, "alpha": N},
      ["evaluator", "predictions"], basis="Percentile bootstrap over items")

    # --- discovery / investigation ---
    T("sia.discovery.candidate_register", "research_discovery",
      "Register a candidate solution with lineage/parent",
      candidate_register,
      {"state": O, "candidate": O, "replace": B}, ["candidate"],
      limitations=stateless + [agent])
    T("sia.discovery.candidate_tree", "research_discovery",
      "Branch/backtrack tree over candidates with lineage",
      candidate_tree, {"state": O, "candidates": A, "current_id": S})
    T("sia.discovery.search_history", "research_discovery",
      "Optimization/search history log with best-so-far curve",
      search_history,
      {"state": O, "event": O, "direction": S}, limitations=stateless)
    T("sia.discovery.ucb_rank", "research_discovery",
      "Exploration-exploitation (UCB1) ranking of candidates", ucb_rank,
      {"candidates": A, "exploration_c": N, "total_visits": I},
      ["candidates"], basis="UCB1 (Auer et al.)")
    T("sia.discovery.convergence", "research_discovery",
      "Convergence/plateau assessment of a metric series",
      convergence_assess,
      {"series": A, "window": I, "tolerance": N, "direction": S},
      ["series"])
    T("sia.discovery.negative_results", "research_discovery",
      "Negative-result registry (preserved, categorized)", negative_results,
      {"state": O, "record": O}, limitations=stateless)
    T("sia.discovery.research_memory", "research_discovery",
      "Structured research notes with provenance + keyword recall",
      research_memory,
      {"state": O, "note": O, "query": S, "top_k": I},
      limitations=stateless)
    T("sia.discovery.novelty_check", "research_discovery",
      "Lexical TF-IDF similarity vs registered prior work", novelty_check,
      {"candidate_text": S, "prior_work": A, "similarity_threshold": N},
      ["candidate_text", "prior_work"],
      limitations=["Lexical similarity, not semantic proof of novelty"],
      basis="TF-IDF cosine similarity")

    # --- ablation / replication ---
    T("sia.ablation.plan", "ablation",
      "Ablation plan: removal/substitution/parameter/feature/factorial",
      ablation_plan,
      {"mode": S, "components": A, "substitutions": O, "parameter_grid": O,
       "base_config": O, "factors": O, "include_pairs": B, "full_grid": B},
      ["mode"])
    T("sia.ablation.analyze", "ablation",
      "Ablation effects vs full config (CIs, Cohen's d)", ablation_analyze,
      {"full": {}, "variants": A, "alpha": N}, ["full", "variants"])
    T("sia.ablation.factorial_analyze", "ablation",
      "Factorial main effects and interaction effects",
      ablation_factorial_analyze, {"results": A}, ["results"],
      basis="Two-level factorial effects; interaction = difference of differences")
    T("sia.ablation.replication", "ablation",
      "Multi-seed replication aggregation and robustness",
      replication_analyze,
      {"groups": {}, "reference_value": N, "threshold": N, "alpha": N},
      ["groups"])
    T("sia.ablation.generalization_gap", "ablation",
      "Dev vs holdout generalization gap", generalization_gap,
      {"dev": {}, "holdout": {}, "direction": S, "tolerance": N, "alpha": N},
      ["dev", "holdout"])

    # --- evidence extension ---
    T("sia.evidence.graph_audit", "evidence",
      "Claim-evidence graph audit: unsupported/contradictory/retracted/cycles",
      evidence_graph_audit, {"claims": A, "evidence": A}, ["claims"])
    T("sia.evidence.quality_score", "evidence",
      "Evidence quality scoring by design hierarchy",
      evidence_quality_score, {"evidence": A}, ["evidence"],
      basis="Evidence design hierarchy with transparent adjustments")
    T("sia.evidence.citation_validate", "evidence",
      "Offline citation format/DOI validation", citation_validate,
      {"citations": A, "current_year": I}, ["citations"],
      limitations=["Offline format check only; existence needs "
                   "sia.fact.verify_doi with network permission"])
    T("sia.evidence.claim_version", "evidence",
      "Versioned claims (append-only, retraction as a version)",
      claim_version,
      {"state": O, "claim_id": S, "text": S, "classification": S,
       "retracted": B, "reason": S, "timestamp": N},
      ["claim_id", "text"], limitations=stateless)

    # --- post-hoc analysis ---
    posthoc_lim = ["Labelled exploratory unless a preregistration id is supplied"]
    T("sia.posthoc.error_analysis", "statistics",
      "Error/failure-mode analysis over result records",
      posthoc_error_analysis, {"records": A, "top_k": I,
                               "analysis_label": S, "preregistration_id": S},
      ["records"], limitations=posthoc_lim)
    T("sia.posthoc.outliers", "statistics",
      "Outlier investigation (IQR fences, z-score, MAD) with context",
      posthoc_outliers, {"values": A, "records": A, "z_threshold": N,
                         "analysis_label": S, "preregistration_id": S},
      limitations=posthoc_lim)
    T("sia.posthoc.subgroup", "statistics",
      "Subgroup analysis with small-n and multiple-comparison warnings",
      posthoc_subgroup, {"records": A, "group_field": S, "value_field": S,
                         "alpha": N, "analysis_label": S,
                         "preregistration_id": S},
      ["records"], limitations=posthoc_lim)
    T("sia.posthoc.residuals", "statistics",
      "Residual analysis: bias, skew/kurtosis, heteroscedasticity",
      posthoc_residuals, {"y_true": A, "y_pred": A, "residuals": A,
                          "analysis_label": S, "preregistration_id": S},
      limitations=posthoc_lim)
    T("sia.posthoc.robustness", "statistics",
      "Robustness across perturbation conditions", posthoc_robustness,
      {"conditions": A, "direction": S, "threshold": N,
       "analysis_label": S, "preregistration_id": S},
      ["conditions"], limitations=posthoc_lim)

    # --- campaign management ---
    T("sia.campaign.manifest", "campaign",
      "Create/validate a campaign manifest (DAG-validated)",
      campaign_manifest, {"manifest": O, "validate_only": B}, ["manifest"],
      limitations=[agent])
    T("sia.campaign.experiment_record", "campaign",
      "Record experiment status/result in the campaign registry",
      campaign_experiment_record,
      {"state": O, "experiment_id": S, "status": S, "result": {},
       "partial_result": {}, "duration_s": N, "error": S, "create": B,
       "depends_on": A, "tool": S, "timestamp": N},
      ["experiment_id", "status"], limitations=stateless)
    T("sia.campaign.budget", "campaign",
      "Budget tracking with exceeded/warning enforcement flags",
      campaign_budget,
      {"state": O, "usage": O, "experiment_id": S, "enforce": B,
       "timestamp": N}, limitations=stateless)
    T("sia.campaign.progress", "campaign",
      "Campaign progress report (status, ready set, budget, ETA estimate)",
      campaign_progress, {"state": O}, limitations=stateless)
    T("sia.campaign.checkpoint", "campaign",
      "Checkpoint/resume campaign state (workspace JSON if attached)",
      campaign_checkpoint,
      {"action": S, "state": O, "checkpoint": O, "filename": S,
       "save_to_workspace": B, "timestamp": N}, limitations=stateless)
    T("sia.campaign.failure_recovery", "campaign",
      "Failure-recovery bookkeeping; partial results preserved",
      campaign_failure_recovery,
      {"state": O, "experiment_id": S, "error": S, "partial_result": {},
       "max_retries": I, "reset_to_planned": B},
      ["experiment_id"], limitations=stateless)

    # --- inspector ---
    T("sia.inspector.inspect", "inspector",
      "Machine-readable inspection of workspace/campaign/discovery state",
      inspector_inspect,
      {"campaign_state": O, "candidates": A, "state": O, "access_log": A,
       "claims": A, "evidence": A, "extra": {}, "include_workspace": B,
       "verify_artifacts": B, "timestamp": N})
    T("sia.inspector.html_report", "inspector",
      "Static local HTML inspection report (no server required)",
      inspector_html_report,
      {"title": S, "inspection": O, "campaign_state": O, "access_log": A,
       "claims": A, "evidence": A, "extra": {}, "save_to_workspace": B,
       "filename": S, "include_workspace": B, "verify_artifacts": B,
       "timestamp": N},
      limitations=["Static HTML string/file only; no HTTP server"])
    return reg
