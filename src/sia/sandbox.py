"""Sandboxed Python execution in a subprocess with resource limits.

Honest limits: this is process isolation with CPU/memory/time limits and a
network-blocking prelude. It is NOT a security boundary equivalent to a
container/VM; untrusted code should additionally run in an OS-level sandbox.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time

from .errors import ValidationError

_PRELUDE = '''
import socket as _s
def _blocked(*a, **k):
    raise OSError("network access is disabled in the Sia sandbox")
_s.socket = _blocked
_s.create_connection = _blocked
try:
    import _socket as _ls
    _ls.socket = _blocked
except Exception:
    pass
'''

_RUNNER = '''
import json, sys, traceback
code = sys.stdin.read()
ns = {"__name__": "__main__"}
try:
    exec(compile(code, "<sia-sandbox>", "exec"), ns)
    result = ns.get("RESULT")
    print("__SIA_RESULT__" + json.dumps({"ok": True, "result": result}, default=str))
except BaseException as e:
    print("__SIA_RESULT__" + json.dumps(
        {"ok": False, "error": type(e).__name__ + ": " + str(e),
         "traceback": traceback.format_exc()[-2000:]}))
'''


def _limits(cpu_seconds, memory_mb):
    def apply():
        try:
            import resource
            mem = memory_mb * 1024 * 1024
            # Apply each limit independently: one failure must not
            # silently drop the remaining limits.
            for res, lim in ((resource.RLIMIT_CPU,
                              (cpu_seconds, cpu_seconds + 1)),
                             (resource.RLIMIT_AS, (mem, mem)),
                             (resource.RLIMIT_NOFILE, (64, 64)),
                             (resource.RLIMIT_FSIZE,
                              (64 * 1024 * 1024, 64 * 1024 * 1024)),
                             (resource.RLIMIT_CORE, (0, 0)),
                             (resource.RLIMIT_NPROC, (128, 128))):
                try:
                    resource.setrlimit(res, lim)
                except Exception:
                    pass
        except Exception:
            pass
    return apply


def run_sandboxed(code, timeout_s=10, memory_mb=512, allow_network=False):
    if not isinstance(code, str) or not code.strip():
        raise ValidationError("code must be a non-empty string")
    if len(code) > 1024 * 1024:
        raise ValidationError("code exceeds 1 MiB cap")
    if timeout_s <= 0 or timeout_s > 300:
        raise ValidationError("timeout_s must be in (0, 300]")
    if not isinstance(memory_mb, (int, float)) or \
            not 16 <= memory_mb <= 16384:
        raise ValidationError("memory_mb must be in [16, 16384]")
    full = code if allow_network else _PRELUDE + "\n" + code
    started = time.time()
    with tempfile.TemporaryDirectory(prefix="sia-sandbox-") as tmp:
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
               "HOME": tmp, "TMPDIR": tmp, "PYTHONDONTWRITEBYTECODE": "1"}
        # stdout/stderr go to files inside the temp dir, NOT pipes:
        # RLIMIT_FSIZE then caps runaway printing (a pipe would let a
        # child exhaust parent memory via capture_output).
        out_path = os.path.join(tmp, ".stdout")
        err_path = os.path.join(tmp, ".stderr")
        try:
            with open(out_path, "wb") as out_fh, \
                    open(err_path, "wb") as err_fh:
                proc = subprocess.run(
                    [sys.executable, "-I", "-c", _RUNNER],
                    input=full.encode(), stdout=out_fh, stderr=err_fh,
                    timeout=timeout_s, cwd=tmp, env=env,
                    preexec_fn=_limits(int(timeout_s) + 1, memory_mb)
                    if os.name == "posix" else None)
            rc, timed_out = proc.returncode, False
        except subprocess.TimeoutExpired:
            rc, timed_out = None, True
        def _tail(path, limit=256 * 1024):
            try:
                size = os.path.getsize(path)
                with open(path, "rb") as fh:
                    if size > limit:
                        fh.seek(size - limit)
                    return fh.read().decode("utf-8", "replace")
            except OSError:
                return ""
        stdout, stderr = _tail(out_path), _tail(err_path)
    result, user_stdout = None, stdout
    marker = "__SIA_RESULT__"
    if marker in stdout:
        user_stdout, _, tail = stdout.partition(marker)
        try:
            result = json.loads(tail.strip().splitlines()[0])
        except Exception:
            result = {"ok": False, "error": "unparsable sandbox result"}
    return {
        "ok": bool(result and result.get("ok")) and not timed_out,
        "result": result.get("result") if result else None,
        "error": ("timeout after %ss" % timeout_s) if timed_out
                 else (result.get("error") if result else
                       f"process exited rc={rc} without a result"),
        "stdout": user_stdout[-4000:], "stderr": stderr[-2000:],
        "returncode": rc, "timed_out": timed_out,
        "duration_s": time.time() - started,
        "isolation": {
            "process": "separate subprocess, isolated interpreter (-I)",
            "network": "allowed by explicit request" if allow_network
                       else "blocked via socket prelude",
            "memory_limit_mb": memory_mb, "timeout_s": timeout_s,
            "warning": "Process isolation only; not a container/VM security boundary.",
        },
    }


def sandbox_tool(params, ctx):
    if params.get("allow_network") and not (
            getattr(ctx, "network_allowed", False)
            or "network" in getattr(ctx, "permissions", set())):
        from .errors import PermissionDenied
        raise PermissionDenied(
            "allow_network requires explicit network permission in the "
            "execution context; sandbox permission alone is not enough")
    return run_sandboxed(params["code"],
                         timeout_s=float(params.get("timeout_s", 10)),
                         memory_mb=int(params.get("memory_mb", 512)),
                         allow_network=bool(params.get("allow_network", False)))
