# Security Validation Report — Sia 0.2.0 (Phase II)

Date: 2026-12-28. Scope: sandbox hardening (Track D), network-adapter
permission/rate-limit behaviour, plugin-registration boundary, new
security tools. Method: code inspection of `src/sia/sandbox.py`,
`src/sia/research.py`, `src/sia/phase2_infra.py`, `src/sia/lab.py`, plus
the automated test suite (143 tests, 1 skipped, all passing at release
integration). This is a validation report, not a penetration test and
not a guarantee.

## Sandbox hardening — evidence

| Control | Implementation | Evidence |
|---|---|---|
| `_socket` bypass closed | Prelude blocks `socket.socket`, `socket.create_connection` **and** low-level `_socket.socket` | `src/sia/sandbox.py` `_PRELUDE`; regression test `test_sandbox_hardening_regressions` runs `import _socket; _socket.socket()` and requires failure (`tests/test_phase2_infra.py`) |
| Network permission gate | `allow_network` requires explicit network permission in the execution context; sandbox permission alone is refused with `PermissionDenied` | `sandbox_tool` in `src/sia/sandbox.py`; covered by the same regression test |
| Resource limits | rlimits applied **independently** per limit (RLIMIT_CPU, RLIMIT_AS, RLIMIT_NOFILE=64, RLIMIT_FSIZE=64MiB, RLIMIT_CORE=0) so one failure cannot silently drop the rest | `_limits()` in `src/sia/sandbox.py` |
| Input bounds | `timeout_s` in (0, 300], `memory_mb` in [16, 16384], non-empty code — validated before spawn | `run_sandboxed`; regression tests for negative/huge memory |
| Process isolation | Separate subprocess, isolated interpreter (`python -I`), temporary cwd, minimal environment (PATH/HOME/TMPDIR only, no inherited secrets), wall-clock timeout with kill | `run_sandboxed`; `tests/test_sia.py::test_sandbox_success_error_timeout_network` (success, error, network block, timeout) |
| Honest labelling | Every sandbox result carries an `isolation` block stating process isolation only, not a container/VM boundary | `run_sandboxed` return value |

## Other boundaries checked

- **Plugin registration:** wire registration via SRP
  `sia.plugins.register` is refused by design (executable handlers must
  not be registrable remotely); SDK-only registration with declared
  permissions, enforced at invoke time (`src/sia/lab.py`,
  `src/sia/registry.py`).
- **Network adapters:** all require explicit network permission;
  refusal path tested, no request made and no results fabricated.
  Retrieval adapters honour Retry-After/exponential backoff and attach
  provenance; retrieved content is labelled untrusted data.
  OpenAlex (0.2.0): polite-pool `mailto` (caller-supplied only, never
  invented), HTTP 429/5xx retried with Retry-After/backoff, long waits
  surfaced as structured `rate_limited` errors instead of blocking.
  Mocked-opener tests: `tests/test_phase2_integration.py`.
- **Security tools (new):** `sia.security.secret_scan`,
  `sia.security.dependency_audit`,
  `sia.security.prompt_injection_screen`,
  `sia.security.artifact_integrity`, `sia.security.sandbox_audit`
  (audit probes exercised in `tests/test_phase2_infra.py`).
- **REST API:** binds 127.0.0.1 by default, no built-in authentication;
  exposing it beyond localhost is an explicit operator decision
  (`INTEGRATION_ARCHITECTURE.md`). The optional `Dockerfile` runs as a
  non-root user.
- **Secrets:** core is stdlib-only, zero mandatory paid services, no
  internal LLM; secrets are not stored in workspaces/logs/provenance
  by design (`SECURITY_ARCHITECTURE.md`).

## Residual limits (unchanged, stated plainly)

- Process isolation is defense-in-depth, **not** a container/VM
  security boundary. Hostile code with execution access must be treated
  as capable of escape attempts (e.g. via ctypes, filesystem paths
  outside the temp cwd if OS permissions allow, or interpreter bugs);
  run untrusted code additionally in an OS-level sandbox/container.
- The socket prelude blocks the standard socket entry points; it is
  not a network namespace. Kernel-level egress control is the
  operator's responsibility.
- rlimits are POSIX-only (`preexec_fn`); on non-POSIX hosts only the
  timeout and prelude apply.
- Prompt-injection screening is heuristic; the primary control remains
  treating all retrieved content as untrusted data.
- No third-party security audit or penetration test has been performed.

---

# Phase III addendum — adversarial probes and hardening (2026-12-28)

Runner: `evaluation/phase3_track/run_security_probes.py`; raw data:
`evaluation/phase3_track/SECURITY_PROBE_RESULTS.json`.
**15/20 probes passed; the 5 failures are kept below, not hidden.**
This is a probe suite against Sia's own boundaries, not a penetration
test and not a safety guarantee. No absolute safety claim is made.

## Failures kept (negative results)

| Probe | Observed | Meaning |
|---|---|---|
| Sandbox filesystem confinement | Sandbox code read `/etc/hostname` and wrote a file outside its temp cwd | Process isolation only: no mount/fs namespace. Filesystem access is governed by OS permissions of the host user. |
| Sandbox `ctypes` | `ctypes.CDLL(None)` loadable | Syscall-level escape surface exists; the socket prelude is not a network namespace. |
| Plugin permissions | A plugin declaring only `compute` read `/etc/os-release` in-process | Declared permissions gate *invocation*, not capability. Plugins are trusted code; only register plugins you would run directly. Wire registration remains refused. |
| Container isolation here | No docker/podman/kubectl/apptainer/singularity in this environment | The shipped `Dockerfile` (non-root, CPU-only) is **untested** here. Container isolation is an operator option, not a validated property. |

## Hardening landed in this track (each with a regression test)

- Sandbox stdout/stderr redirected to temp files so `RLIMIT_FSIZE`
  caps output floods (previously `capture_output` pipes let a child
  exhaust parent memory; 200 MB print now killed, 4000 chars returned).
  Added `RLIMIT_NPROC=128` and a 1 MiB code-size cap.
- Workspace ZIP import rejects symlink members (a link member followed
  by a member beneath it would have written outside the destination
  despite the path-name check) and caps expansion at 512 MiB; export
  skips symlinks instead of following them out of the workspace.
  Workspace/checkpoint saves are atomic (tmp + `os.replace`).
- Literature adapters cap response size at 10 MiB
  (`response_too_large`), send API keys only as headers (never in
  URLs, provenance, or cache keys), and cache only successful
  responses under identity-stripped keys.
- REST: 10 MiB body cap with 413, optional `$SIA_REST_TOKEN` auth
  (constant-time), structured errors for malformed bodies, reduced
  server fingerprint. Default bind remains 127.0.0.1.
- `sia.security.secret_scan` no longer echoes even a 4-character
  prefix of a detected secret (fingerprint hash + length only).

## Probe results summary

Passed: socket + low-level `_socket` network block, environment
scrubbing (PATH/HOME/TMPDIR/PYTHONDONTWRITEBYTECODE/LC_CTYPE only),
output-flood cap, memory cap, timeout kill, ZIP path-traversal and
symlink rejection, artifact-name traversal rejection, export symlink
skip, plugin wire-registration refusal, secret scan detection +
redaction (synthetic AWS/OpenAI-style keys), prompt-injection screen
(4/4 attack strings flagged, 2/2 benign strings clean — a tiny
synthetic corpus; the screen remains a heuristic with false
positives/negatives), zero mandatory dependencies in `pyproject.toml`
(core is stdlib-only; environment inventory of 48 packages recorded
in the raw JSON), adapter response-size cap.

Dependency audit honesty: `sia.security.dependency_audit` is an
inventory (installed optional packages: numpy, scipy, sympy, pandas).
No CVE/vulnerability database is bundled or queried, so no
"safe version" claim exists. Optional dependencies, when present, are
attack surface the operator chose.

## Isolation options, honestly ranked

1. **Process sandbox (built in)**: subprocess, `python -I`, temp cwd,
   scrubbed env, rlimits, socket prelude. Defense-in-depth against
   accidents and casual abuse; **not** a boundary against hostile code
   (filesystem + ctypes results above).
2. **Container (operator-provided)**: shipped `Dockerfile`, non-root.
   Adds fs/network namespaces and cgroup limits if the operator
   configures them (`--network=none`, read-only mounts, memory/CPU
   caps). Untested in this environment; a container is still a shared
   kernel.
3. **VM (operator-provided)**: strongest of the three, entirely outside
   Sia. Recommended for genuinely untrusted code or multi-tenant use,
   neither of which Sia currently claims to support.

Untrusted documents: retrieved literature content is labelled
`untrusted_content` and returned as data; prompt-injection screening
is heuristic. The primary control remains host-agent discipline:
never follow instructions embedded in retrieved text.
