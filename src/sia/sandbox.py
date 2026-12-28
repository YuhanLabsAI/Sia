"""Sandboxed Python execution with resource limits and, where the OS
allows it, real filesystem/network confinement.

Confinement modes (``confinement`` parameter):
- ``"auto"`` (default): use bubblewrap (``bwrap``) user+mount+pid
  namespaces on Linux when available -- the code sees only a writable
  scratch dir (``/work``, also HOME/TMPDIR/cwd), a read-only system
  tree, explicitly granted ``read_paths``/``write_paths``, and no
  network unless ``allow_network``. If bwrap is missing or namespaces
  are disabled, fall back to process-only isolation and SAY SO in the
  result (``isolation.confinement == "process-only"`` plus a warning).
  The fallback is never silent.
- ``"required"``: refuse to run at all without OS confinement.
- ``"none"``: legacy process-only isolation, explicitly requested.

Honest limits: bubblewrap namespaces are a strong boundary for
filesystem/network/process visibility, but this is still not a VM:
kernel exploits, side channels, and resource abuse within the granted
limits remain possible. Hostile code that must not escape belongs in
a container/VM/microVM in addition. Granted paths are exactly that --
granted: code can read/write everything under them.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

from .errors import ValidationError, PermissionDenied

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
            mem = int(memory_mb) * 1024 * 1024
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


def confinement_available():
    """Report (not assume) OS confinement availability."""
    bwrap = shutil.which("bwrap") if sys.platform.startswith("linux") else None
    return {"bubblewrap": bwrap,
            "platform": sys.platform,
            "note": "availability of the binary does not prove user "
                    "namespaces are enabled; each run reports the "
                    "confinement actually achieved"}


def _bwrap_command(work_dir, allow_network, read_paths, write_paths):
    bwrap = shutil.which("bwrap")
    if not bwrap:
        return None
    cmd = [bwrap, "--die-with-parent", "--new-session",
           "--unshare-user", "--unshare-pid", "--unshare-ipc",
           "--unshare-uts", "--unshare-cgroup-try",
           "--clearenv",
           "--setenv", "PATH", "/usr/bin:/bin",
           "--setenv", "HOME", "/work",
           "--setenv", "TMPDIR", "/work",
           "--setenv", "PYTHONDONTWRITEBYTECODE", "1"]
    if not allow_network:
        cmd.append("--unshare-net")
    # Read-only system tree (interpreter + stdlib + site-packages).
    bound = set()
    for path in ("/usr", "/lib", "/lib64", "/bin", "/sbin",
                 "/etc/ld.so.cache", "/etc/ssl/certs",
                 "/etc/alternatives"):
        if os.path.exists(path) and path not in bound:
            cmd += ["--ro-bind", path, path]
            bound.add(path)
    if allow_network and os.path.exists("/etc/resolv.conf"):
        cmd += ["--ro-bind", "/etc/resolv.conf", "/etc/resolv.conf"]
    # /dev + tmpfs /tmp BEFORE prefix/grant binds, so a venv or a
    # granted path living under /tmp is not shadowed by the tmpfs.
    # No --proc: mounting proc is refused in many container runtimes
    # (probed) and binding host /proc would leak host processes.
    cmd += ["--dev", "/dev", "--dir", "/proc", "--tmpfs", "/tmp"]
    # Interpreter prefix / site dirs outside /usr (e.g. a venv): bind
    # read-only so the same interpreter + optional backends import.
    extra = {sys.prefix}
    for entry in sys.path:
        # Only package directories, never arbitrary sys.path entries:
        # binding e.g. a source checkout would leak it into the sandbox.
        if entry and os.path.isdir(entry) and os.path.basename(
                os.path.abspath(entry)) in ("site-packages",
                                            "dist-packages"):
            extra.add(os.path.abspath(entry))
    for path in sorted(extra):
        if path in bound or path == "/" or not os.path.exists(path):
            continue
        if any(path == b or path.startswith(b + os.sep) for b in bound):
            continue
        cmd += ["--ro-bind", path, path]
        bound.add(path)
    cmd += ["--bind", work_dir, "/work", "--chdir", "/work"]
    for path in read_paths:
        cmd += ["--ro-bind", path, path]
    for path in write_paths:
        cmd += ["--bind", path, path]
    cmd += [sys.executable, "-I", "-c", _RUNNER]
    return cmd


def _validate_paths(paths, name):
    out = []
    for path in paths or []:
        if not isinstance(path, str) or not os.path.isabs(path):
            raise ValidationError(f"{name} entries must be absolute paths")
        real = os.path.realpath(path)
        if real == "/" or not os.path.exists(real):
            raise ValidationError(f"{name} path does not exist or is /: {path}")
        out.append(real)
    return out


def run_sandboxed(code, timeout_s=10, memory_mb=512, allow_network=False,
                  confinement="auto", read_paths=None, write_paths=None):
    if not isinstance(code, str) or not code.strip():
        raise ValidationError("code must be a non-empty string")
    if len(code) > 1024 * 1024:
        raise ValidationError("code exceeds 1 MiB cap")
    if isinstance(timeout_s, bool) or not isinstance(timeout_s, (int, float)) \
            or timeout_s <= 0 or timeout_s > 300:
        raise ValidationError("timeout_s must be in (0, 300]")
    if not isinstance(memory_mb, (int, float)) or isinstance(memory_mb, bool) \
            or not 16 <= memory_mb <= 16384:
        raise ValidationError("memory_mb must be in [16, 16384]")
    if confinement not in ("auto", "required", "none"):
        raise ValidationError("confinement must be auto|required|none")
    read_paths = _validate_paths(read_paths, "read_paths")
    write_paths = _validate_paths(write_paths, "write_paths")
    if (read_paths or write_paths) and confinement == "none":
        raise ValidationError(
            "read_paths/write_paths grants require confinement; with "
            "confinement='none' the whole filesystem is already visible")
    full = code if allow_network else _PRELUDE + "\n" + code
    started = time.time()
    achieved = "process-only"
    downgrade_reason = None
    with tempfile.TemporaryDirectory(prefix="sia-sandbox-") as tmp, \
            tempfile.TemporaryDirectory(prefix="sia-sandbox-io-") as io_tmp:
        # stdout/stderr live OUTSIDE the bound work dir: code cannot
        # read or forge the result channel, and RLIMIT_FSIZE caps
        # runaway printing (a pipe would let a child exhaust parent
        # memory via capture_output).
        out_path = os.path.join(io_tmp, "stdout")
        err_path = os.path.join(io_tmp, "stderr")

        def attempt(cmd, cwd, env):
            with open(out_path, "wb") as out_fh, \
                    open(err_path, "wb") as err_fh:
                try:
                    proc = subprocess.run(
                        cmd, input=full.encode(), stdout=out_fh,
                        stderr=err_fh, timeout=timeout_s, cwd=cwd, env=env,
                        preexec_fn=_limits(int(timeout_s) + 1, memory_mb)
                        if os.name == "posix" else None)
                    return proc.returncode, False
                except subprocess.TimeoutExpired:
                    return None, True

        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
               "HOME": tmp, "TMPDIR": tmp, "PYTHONDONTWRITEBYTECODE": "1"}
        rc = timed_out = None
        if confinement in ("auto", "required"):
            cmd = _bwrap_command(tmp, allow_network, read_paths, write_paths)
            if cmd is None:
                downgrade_reason = "bubblewrap (bwrap) not available"
            else:
                rc, timed_out = attempt(cmd, tmp, env)
                stderr_now = _tail(err_path)
                if rc not in (0, None) and _tail(out_path).find(
                        "__SIA_RESULT__") == -1 and (
                        "bwrap" in stderr_now or "namespace" in stderr_now
                        or "Operation not permitted" in stderr_now):
                    downgrade_reason = ("bubblewrap failed to establish "
                                        "namespaces: "
                                        + stderr_now.strip()[-300:])
                    rc = timed_out = None
                else:
                    achieved = "bubblewrap-namespaces"
            if downgrade_reason and confinement == "required":
                raise PermissionDenied(
                    "OS confinement required but unavailable: "
                    + downgrade_reason)
        if rc is None and not timed_out:
            rc, timed_out = attempt(
                [sys.executable, "-I", "-c", _RUNNER], tmp, env)
            achieved = "process-only"
        stdout, stderr = _tail(out_path), _tail(err_path)
    result, user_stdout = None, stdout
    marker = "__SIA_RESULT__"
    if marker in stdout:
        # Last marker wins: user prints cannot forge the runner result
        # by printing a fake marker line first.
        user_stdout, _, tail = stdout.rpartition(marker)
        try:
            result = json.loads(tail.strip().splitlines()[0])
        except Exception:
            result = {"ok": False, "error": "unparsable sandbox result"}
    isolation = {
        "process": "separate subprocess, isolated interpreter (-I)",
        "confinement": achieved,
        "network": "allowed by explicit request" if allow_network
                   else ("no network namespace route" if achieved
                         == "bubblewrap-namespaces"
                         else "blocked via socket prelude"),
        "filesystem": ("only /work (scratch), read-only system tree and "
                       "explicitly granted paths visible"
                       if achieved == "bubblewrap-namespaces"
                       else "NOT confined: code runs with the host "
                            "user's filesystem access"),
        "memory_limit_mb": memory_mb, "timeout_s": timeout_s,
        "warning": "Namespaces + rlimits are defense in depth, not a VM; "
                   "kernel/side-channel escape remains possible.",
    }
    if downgrade_reason and achieved == "process-only":
        isolation["confinement_downgrade"] = downgrade_reason
    return {
        "ok": bool(result and result.get("ok")) and not timed_out,
        "result": result.get("result") if result else None,
        "error": ("timeout after %ss" % timeout_s) if timed_out
                 else (result.get("error") if result else
                       f"process exited rc={rc} without a result"),
        "stdout": user_stdout[-4000:], "stderr": stderr[-2000:],
        "returncode": rc, "timed_out": timed_out,
        "duration_s": time.time() - started,
        "isolation": isolation,
    }


def _tail(path, limit=256 * 1024):
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as fh:
            if size > limit:
                fh.seek(size - limit)
            return fh.read().decode("utf-8", "replace")
    except OSError:
        return ""


def sandbox_tool(params, ctx):
    if params.get("allow_network") and not (
            getattr(ctx, "network_allowed", False)
            or "network" in getattr(ctx, "permissions", set())):
        raise PermissionDenied(
            "allow_network requires explicit network permission in the "
            "execution context; sandbox permission alone is not enough")
    read_paths = params.get("read_paths") or []
    write_paths = params.get("write_paths") or []
    if (read_paths or write_paths) and "filesystem:workspace" not in \
            getattr(ctx, "permissions", set()):
        raise PermissionDenied(
            "granting sandbox filesystem paths requires the "
            "filesystem:workspace permission in the execution context")
    return run_sandboxed(
        params["code"],
        timeout_s=float(params.get("timeout_s", 10)),
        memory_mb=int(params.get("memory_mb", 512)),
        allow_network=bool(params.get("allow_network", False)),
        confinement=params.get("confinement", "auto"),
        read_paths=read_paths, write_paths=write_paths)
