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
