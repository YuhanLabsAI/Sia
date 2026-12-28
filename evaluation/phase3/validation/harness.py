#!/usr/bin/env python3
"""Phase III independent validation harness for Sia Research Lab.

Philosophy (binding): the host agent is the scientist, Sia is the laboratory.
No internal LLM, zero paid services. This harness NEVER fabricates a pass:
every check is recorded, failures and exceptions are kept verbatim, and a
check that cannot run is labelled BLOCKED with the reason, not dropped.

Validation-kind labelling (binding distinction):
  * "independent"  - Sia computes the quantity with its own (stdlib) code and
                     the harness compares against a genuinely separate
                     implementation (SciPy/NumPy/closed form/brute force
                     written here). Agreement is evidence about Sia's maths.
  * "integration"  - Sia delegates to a library (numpy/scipy/sympy) for this
                     quantity. Comparing against that same library only proves
                     the wiring/parameterisation is right, NOT that the maths
                     is independently correct. Labelled as such, never
                     upgraded to "independent".
  * "property" / "fuzz_edge" / "determinism" / "calibration" / "regression"
                     - invariant, adversarial-input, repeatability, frequentist
                     coverage, and golden-baseline checks respectively.

Usage:  python3 evaluation/phase3/validation/harness.py
Writes: evaluation/phase3/results/validation_results.json
Exit code 0 iff no FAIL (BLOCKED does not fail the run but is reported).
"""
from __future__ import annotations

import json
import math
import os
import platform
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
PHASE3 = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(PHASE3))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)

RESULTS_PATH = os.path.join(PHASE3, "results", "validation_results.json")
BASELINE_PATH = os.path.join(HERE, "regression_baseline.json")


def _lib_versions():
    out = {"python": sys.version.split()[0], "platform": platform.platform()}
    for name in ("numpy", "scipy", "sympy", "sklearn", "hypothesis", "pandas"):
        try:
            mod = __import__(name)
            out[name] = getattr(mod, "__version__", "present")
        except Exception:
            out[name] = None  # absent: checks needing it must say BLOCKED
    return out


class Blocked(Exception):
    """Raised by a check that cannot run in this environment (kept, labelled)."""


class Checker:
    """Collects check records. A check is a callable taking this Checker and
    calling .record(...) exactly once per assertion, or raising Blocked."""

    def __init__(self, lab):
        self.lab = lab
        self.records = []

    def invoke(self, tool_id, params):
        """Invoke a Sia tool, return its result dict. Exceptions propagate to
        the check, which decides whether raising is the expected behaviour."""
        env = self.lab.invoke(tool_id, params)
        return env["result"]

    def record(self, check_id, kind, tool, description, passed,
               observed=None, expected=None, tolerance=None, detail=""):
        rec = {
            "check_id": check_id, "kind": kind, "tool": tool,
            "description": description,
            "status": "PASS" if passed else "FAIL",
            "observed": _jsonable(observed), "expected": _jsonable(expected),
            "tolerance": tolerance, "detail": detail,
        }
        self.records.append(rec)
        return passed

    def approx(self, check_id, kind, tool, description, observed, expected,
               tol=1e-8, rel=False):
        try:
            diff = abs(float(observed) - float(expected))
            lim = tol * max(1.0, abs(float(expected))) if rel else tol
            ok = math.isfinite(diff) and diff <= lim
            detail = f"|diff|={diff:.3e} limit={lim:.3e}"
        except Exception as exc:  # non-numeric observed is a failure, kept
            ok, detail = False, f"non-numeric comparison: {exc!r}"
        return self.record(check_id, kind, tool, description, ok,
                           observed, expected, tol, detail)

    def expect_error(self, check_id, tool, description, tool_id, params,
                     kind="fuzz_edge"):
        """Adversarial input must raise (or return an explicit error/unavailable
        marker). Silently returning a plausible number is a FAIL."""
        try:
            res = self.invoke(tool_id, params)
        except Exception as exc:
            return self.record(check_id, kind, tool, description, True,
                               observed=f"raised {type(exc).__name__}: {exc}",
                               expected="explicit error")
        blob = json.dumps(res, default=str).lower()
        explicit = any(w in blob for w in
                       ("error", "unavailable", "invalid", "not fabricated"))
        return self.record(
            check_id, kind, tool, description, explicit,
            observed=str(res)[:400],
            expected="explicit error (silent numeric result = FAIL)",
            detail="" if explicit else "SILENT RESULT on invalid input")


def _jsonable(v):
    if isinstance(v, float):
        if math.isnan(v):
            return "NaN"
        if math.isinf(v):
            return "Infinity" if v > 0 else "-Infinity"
        return v
    if isinstance(v, (list, tuple)):
        return [_jsonable(x) for x in v]
    if isinstance(v, dict):
        return {str(k): _jsonable(x) for k, x in v.items()}
    return v


def run_all():
    from sia import SiaLab
    import checks  # sibling module: the actual check functions

    lab = SiaLab()
    ck = Checker(lab)
    started = time.time()
    check_fns = checks.ALL_CHECKS
    for fn in check_fns:
        before = len(ck.records)
        try:
            fn(ck)
            if len(ck.records) == before:
                ck.record(fn.__name__, "harness", None,
                          "check recorded no assertion", False,
                          detail="harness defect: empty check kept as FAIL")
        except Exception as exc:
            if type(exc).__name__ != "Blocked":
                ck.record(fn.__name__, "harness", None, fn.__doc__ or fn.__name__,
                          False, observed="exception in check",
                          detail=traceback.format_exc()[-1500:])
                continue
            ck.record(fn.__name__, "blocked", None, fn.__doc__ or fn.__name__,
                      False, observed="BLOCKED", expected="runnable check",
                      detail=str(exc))
            ck.records[-1]["status"] = "BLOCKED"

    by_status, by_kind = {}, {}
    for r in ck.records:
        by_status[r["status"]] = by_status.get(r["status"], 0) + 1
        k = by_kind.setdefault(r["kind"], {"PASS": 0, "FAIL": 0, "BLOCKED": 0})
        k[r["status"]] = k.get(r["status"], 0) + 1
    payload = {
        "suite": "Sia Phase III independent validation harness",
        "sia_version": lab.version if hasattr(lab, "version") else None,
        "capabilities": {k: lab.capabilities()[k] for k in
                         ("version", "tools", "engines", "optional_backends")},
        "environment": _lib_versions(),
        "duration_s": round(time.time() - started, 3),
        "n_check_functions": len(check_fns),
        "n_assertions": len(ck.records),
        "by_status": by_status, "by_kind": by_kind,
        "failures_kept": [r for r in ck.records if r["status"] != "PASS"],
        "records": ck.records,
        "honesty_note": (
            "integration = Sia delegates to the same library used for "
            "comparison (wiring evidence only). independent = separate "
            "implementation. BLOCKED checks are listed, never dropped. "
            "sklearn/hypothesis absent in this environment (see "
            "environment); property tests are hand-rolled seeded generators, "
            "not Hypothesis, and are labelled as such."),
    }
    os.makedirs(os.path.dirname(RESULTS_PATH), exist_ok=True)
    with open(RESULTS_PATH, "w") as fh:
        json.dump(payload, fh, indent=1)
    print(json.dumps({k: payload[k] for k in
                      ("n_check_functions", "n_assertions", "by_status",
                       "by_kind", "duration_s")}, indent=1))
    for r in payload["failures_kept"]:
        print(f"[{r['status']}] {r['check_id']} ({r['kind']}/{r['tool']}): "
              f"{r['description']} :: {r['detail'][:200]}")
    print("wrote", RESULTS_PATH)
    return 0 if by_status.get("FAIL", 0) == 0 else 1


if __name__ == "__main__":
    raise SystemExit(run_all())
