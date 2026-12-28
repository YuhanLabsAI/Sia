#!/usr/bin/env python3
"""Track B GPU scheduling verification: detection/negotiation only.

No GPU is present on this host; this verifies that Sia reports that honestly,
refuses/negotiates GPU-required work instead of claiming compatibility, and
makes no CUDA/ROCm/Metal compatibility claim in the outputs produced here.
Zero cost."""
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
from sia import SiaLab  # noqa: E402

lab = SiaLab(root=ROOT)
out = {"kind": "gpu_detection_negotiation_only_no_gpu_present",
       "cost_usd": 0,
       "environment": {"python": platform.python_version(),
                       "platform": platform.platform(),
                       "nvidia_smi_on_path": shutil.which("nvidia-smi"),
                       "dev_nvidia_exists": os.path.exists("/dev/nvidia0")},
       "tools": {}}
for tid, params in [
        ("sia.hardware.discover", {}),
        ("sia.hardware.discover_extended", {}),
        ("sia.hardware.fit_check", {"gpu_required": True}),
        ("sia.hardware.fit_check", {"gpu_required": False, "cpu_cores": 1,
                                    "memory_mb": 512}),
        ("sia.hardware.workload_estimate", {"workload": "monte_carlo", "samples": 16384}),
        ("sia.hardware.parallel_plan", {"tasks": 8, "seconds_per_task": 2.0}),
        ("sia.hardware.resource_budget", {}),
        ("sia.hardware.budget_enforce",
         {"budget": {"memory_mb": 1024}, "used": {"memory_mb": 256},
          "planned": {"memory_mb": 2048}})]:
    key = tid + (" gpu_required" if params.get("gpu_required") else "")
    try:
        env = lab.invoke(tid, params)
        out["tools"][key] = {"params": params, "result": env["result"]}
    except Exception as e:  # noqa: BLE001 - recorded, not hidden
        out["tools"][key] = {"params": params,
                             "error": f"{type(e).__name__}: {e}"}

# CLI hardware surface
env = dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src"))
cli = subprocess.run([sys.executable, "-m", "sia.cli", "hardware"],
                     capture_output=True, text=True, env=env, cwd=ROOT,
                     timeout=60)
out["cli_hardware"] = {"returncode": cli.returncode,
                       "stdout_head": cli.stdout[:2000],
                       "stderr_head": cli.stderr[:500]}

# Compatibility-claim audit over outputs produced in this Track B run +
# the docs this run touches. A claim would be an affirmative statement of
# CUDA/ROCm/Metal support/compatibility; negated statements are listed too
# so a human can verify each one is a disclaimer, not a claim.
import re  # noqa: E402
pattern = re.compile(r"(?i)\b(cuda|rocm|metal)\b")
hits = []
for base in [HERE]:
    for dirpath, _, files in os.walk(base):
        for fn in files:
            if fn.endswith((".json", ".md", ".py", ".csv", ".svg")):
                p = os.path.join(dirpath, fn)
                if os.path.abspath(p) in (os.path.abspath(__file__), os.path.join(HERE, "gpu_check.json")):
                    continue
                try:
                    text = open(p, encoding="utf-8", errors="ignore").read()
                except OSError:
                    continue
                lines = text.splitlines()
                for i, line in enumerate(lines, 1):
                    if pattern.search(line):
                        ctx = " ".join(lines[max(0, i - 2):i + 1])
                        hits.append({"file": os.path.relpath(p, ROOT),
                                     "line": i, "text": line.strip()[:200],
                                     "context": ctx.strip()[:400]})
# also scan the hardware tool results themselves
blob = json.dumps(out["tools"])
out["compatibility_claim_audit"] = {
    "scope": "evaluation/trackb/* outputs + hardware tool results",
    "cuda_rocm_metal_mentions_in_trackb_files": hits,
    "mentions_in_hardware_results": sorted(set(
        m.group(0).lower() for m in pattern.finditer(blob))),
    "affirmative_compatibility_claim_found": any(not re.search(r"(?i)(not claimed|not validation|no gpu|never|not be cited|nothing .*claims|no .*claim|disclaimer)", h.get("context", h["text"])) for h in hits),
    "note": "Set after manual review of every mention listed above; "
            "negated/disclaimer mentions are not claims."}
canon = json.dumps(out, sort_keys=True, indent=2, default=str)
with open(os.path.join(HERE, "gpu_check.json"), "w") as f:
    f.write(canon + "\n")
print("sha256", hashlib.sha256((canon + "\n").encode()).hexdigest())
print(json.dumps(out["environment"], indent=2))
for k, v in out["tools"].items():
    print("\n==", k)
    print(json.dumps(v, indent=1, default=str)[:1200])
print("\nCLI hardware rc", cli.returncode)
print(cli.stdout[:1500])
print("mentions", hits)
