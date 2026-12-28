# Interface Equivalence Report — Sia Research Lab (Phase III track)

Date: 2026-12-28. Runner:
`evaluation/phase3_track/run_interface_equivalence.py`; raw data:
`evaluation/phase3_track/INTERFACE_EQUIVALENCE_RESULTS.json`.
**19/19 checks passed.**

## BCG rerun across the four interfaces

The BCG meta-analysis pooling call (`sia.meta.pool`, Colditz 1994,
13 trials, `evaluation/trackb/bcg_data.csv`) was executed through the
Python SDK, CLI (subprocess, `--params-file`), MCP stdio (subprocess,
JSON-RPC), REST (`POST /invoke`, localhost), and SRP-over-REST
(`POST /srp`):

- Result SHA-256 identical on all five paths:
  `2e4ba599482d614e15c85b7932dc129dddbfca864659157d98c8aa6ff7ac0619`
- Fixed-effect log OR −0.436139, DL random-effects −0.747392
  (matches the published-reference study in `evaluation/trackb/`).
- Provenance `params_sha256` and `result_sha256` identical across
  SDK/CLI/MCP/REST; envelope key set identical.
- Tool catalogue identical (202 tools via MCP `tools/list` and REST
  `GET /tools`); every MCP `inputSchema` equals the registry schema.
- Latency (shared VM): SDK 49 ms, REST 269 ms, CLI subprocess 1.19 s,
  MCP subprocess (7 messages) 2.08 s. Subprocess interfaces pay cold
  import (~0.86 s, see PERFORMANCE_REPORT.md) every invocation; REST
  and SDK amortise it. This is a real ergonomic cost of CLI/MCP
  one-shot use, stated plainly.

Caveat: all four interfaces share one in-process registry
implementation. Equivalence proven here is transport/schema/error/
provenance mapping, not independent reimplementation.

## Errors, permissions, version negotiation

- Same invalid input → `validation_error` on SDK, CLI (exit 1), MCP
  (`isError` + structured content), REST (HTTP 400).
- Unknown MCP tool → structured `not_found`; unknown REST route → 404.
- Oversized REST body (>10 MiB) → 413 (bounded drain so clients get
  the status instead of a broken pipe; fixed in this track).
- Network tool without permission → `permission_denied` on SDK and SRP.
- SRP protocol 1.0 accepted, 2.0 rejected with `version_mismatch`
  (REST and CLI `--protocol-version`, exit 1).
- MCP `initialize` now negotiates honestly: supported revisions
  (2024-11-05, 2025-03-26, 2025-06-18) are echoed; anything else gets
  2024-11-05 offered back instead of a false echo (fixed in this
  track). `tools/call` without a name → JSON-RPC −32602.
- Optional REST token auth (`$SIA_REST_TOKEN`, Bearer or
  `X-Sia-Token`, constant-time compare): 401 without, 200 with
  (added in this track). Unset = no auth; only appropriate on the
  default 127.0.0.1 bind. In-request permissions remain
  caller-asserted on every interface — they are a cooperative
  contract, not authentication. CLI/MCP inherit OS-user privileges.

## Cancellation, resume, artifact export

- `sia.execution.cancel` via SRP accepted; cooperative semantics
  measured in PERFORMANCE_REPORT.md (running node not interrupted).
- Checkpoint → `sia.execution.resume` round-trip preserves results
  byte-identically and does not re-run completed nodes.
- Artifact export via SRP: RO-Crate JSON-LD (structural gaps in
  COMPARATIVE_EVALUATION_REPORT.md) and ZIP with SHA-256; symlinks
  are skipped on export and rejected on import (security track).

## Remaining interface gaps (backlog, not claims)

- No streaming/progress events on any interface; long tools are
  request/response only.
- MCP exposes tools only (no resources/prompts endpoints), stdio only.
- REST has no TLS, rate limiting, or per-user identity; token auth is
  a shared secret. Do not expose beyond localhost without a real
  reverse proxy.
- CLI one-shot cold-start cost (above); a daemon mode does not exist.

## SRP 1.0 equivalence (2026-12-28)

Evidence: `tests/test_srp1_interfaces.py` (13 tests) +
`sia conformance` (18/18 in a clean venv install).

- Same integrate call via SDK, CLI subprocess, MCP `tools/call`, MCP
  `sia.srp.dispatch`, REST `POST /invoke` and REST `POST /srp`:
  identical result SHA-256 and identical provenance
  params/result hashes on every path; `request_id` echoed over REST.
- Same invalid input → same error code on SDK (exception), SRP
  envelope and MCP `isError` structured content. CLI errors are
  structured JSON (exit 1 operation / 2 parse), never tracebacks.
- MCP is no longer a reduced interface: `sia.srp.dispatch` reaches
  all 29 SRP operations; resources (`sia://capabilities|protocol|
  tools`) and prompts endpoints added; malformed messages (non-object,
  bad arguments, bad `_sia_options`) return JSON-RPC errors instead
  of crashing the stdio loop; `tools/list` honours cursors while
  returning the full 203-tool catalogue (202 + dispatch) by default.
- REST: SRP error codes map to HTTP statuses (404/403/409/...),
  convenience routes for workspace checkpoint/restore/branch and
  protocol description, bounded handler threads, 30 s socket
  timeout, non-loopback bind refused without `$SIA_REST_TOKEN`.
- Remaining gaps (unchanged, stated plainly): no streaming/progress
  events; MCP stdio only; REST has no TLS/rate-limiting/per-user
  identity — localhost or a real reverse proxy only.
