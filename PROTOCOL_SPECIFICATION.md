# Sia Research Protocol (SRP) 1.0 Specification

SRP is a versioned, open, machine-readable research protocol. The host
agent is the scientist; SRP exposes instruments, storage, provenance
and execution mechanics — never objectives or conclusions. Transport
is JSON: in-process SDK calls, CLI, MCP (JSON-RPC over stdio) and REST
all carry the same operation semantics, verified by the equivalence
tests in `tests/test_srp1_interfaces.py`. SRP reuses established
standards (JSON Schema, OpenAPI, MCP, W3C PROV, RO-Crate) instead of
reinventing transport.

The machine-readable contract is authoritative and generated from the
live registry (`scripts/regenerate_schemas.py`):

- `schemas/srp-request.schema.json` — request envelope
- `schemas/srp-response.schema.json` — response envelope
- `schemas/srp-operations.json` — every operation + params schema
  (also returned at runtime by `sia.protocol.describe`)
- `schemas/openapi.json` — REST surface
- `schemas/tool-registry.json` — engines/tools snapshot

Conformance: `sia conformance` runs the SRP 1.0 suite (18 checks:
versioning, malformed-input rejection, known answers, injection
refusal, workspace checkpoint/branch/restore, graph
checkpoint/resume, sandbox confinement). A check that cannot run in
the environment reports `skipped` with the reason, never a pass.

## Request / response

Request: `{operation, params?, protocol_version?, request_id?}`

- `operation` — one of the 29 operations below.
- `params` — object, validated against the operation's schema.
  Unknown keys are rejected (`validation_error`), as are non-JSON
  values, non-finite numbers, nesting deeper than 100, and payloads
  over 10 MiB (`payload_too_large`).
- `protocol_version` — `"1.0"` form. Same major is accepted (minor
  additions are backwards compatible); a different major is rejected
  with `version_mismatch`, never silently reinterpreted.
- `request_id` — optional string ≤128 chars, echoed in the response;
  server-generated when absent.

Response: `{ok, operation, protocol_version, request_id, duration_s,
result | error}` — exactly one of `result` / `error` is present.
`error` is `{code, message, details}` with a stable machine-readable
`code` (see `sia.protocol.describe` for the code → HTTP status map).
Results are strict JSON: non-finite floats are encoded as
`{"$nonfinite": "NaN"|"Infinity"|"-Infinity"}` rather than invalid
bare tokens. Tool invocation envelopes additionally carry
`execution_id`, `tool_version`, timings and `provenance`
(`params_sha256`, `result_sha256`, `network_allowed`).

## Operations (29)

Discovery: `sia.capabilities.list`, `sia.protocol.describe`,
`sia.engines.list`, `sia.engines.describe`, `sia.tools.list`,
`sia.tools.describe`, `sia.skills.list`, `sia.skills.load`,
`sia.prompts.list`, `sia.prompts.get`, `sia.resources.inspect`

Execution: `sia.tools.invoke`, `sia.graph.create`,
`sia.graph.update`, `sia.graph.execute`, `sia.execution.status`,
`sia.execution.cancel`, `sia.execution.checkpoint`,
`sia.execution.resume`, `sia.validation.run`

Workspace (long-horizon): `sia.workspace.create`,
`sia.workspace.open`, `sia.workspace.checkpoint`,
`sia.workspace.restore`, `sia.workspace.branch`,
`sia.workspace.checkpoints`, `sia.artifacts.export`,
`sia.evidence.query`

Refused by design: `sia.plugins.register` — plugin tools carry
executable handlers, so wire registration is always refused; plugins
register through the Python SDK (`lab.register_plugin_tool`) with
declared permissions. This prevents remote code registration.

The 23-operation draft shipped in packages 0.1.0–0.3.0 is a strict
subset: SRP 1.0 final adds the six long-horizon/self-description
operations additively, so draft clients keep working unchanged.

## Long-horizon semantics

- **Workspace checkpoint** — immutable snapshot of state + artifacts
  under `checkpoints/<id>/` with a SHA-256 manifest (state hash +
  per-artifact hashes + parent checkpoint). Checkpointing refuses
  corrupt artifacts.
- **Restore** — verifies every hash before touching live state; a
  tampered checkpoint is refused, never partially applied. Content
  returns to the checkpoint exactly (artifacts added later are
  removed); provenance is append-only, so the restore itself is
  recorded and intervening history is not erased.
- **Branch** — forks an independent workspace (new workspace id,
  recorded parent + branch-point checkpoint, checkpoint history
  carried over). Branches diverge freely; nothing syncs implicitly.
  There is no merge operation in 1.0 — merging scientific state is a
  host-agent decision, using `sia.workspace.checkpoints` with
  `compare=[a, b]` to see artifact/decision differences.
- **Graph checkpoint/resume** — `sia.graph.execute` accepts
  `checkpoint_path` for a durable, hash-verified checkpoint after
  every node; `sia.execution.resume` rebuilds the graph with full
  structural validation and does not re-run completed nodes.
  Cancellation is cooperative: a running node finishes, dependents
  do not start.
- Saves are atomic (tmp + fsync + rename + directory fsync) and
  guarded by an advisory file lock for cooperating processes sharing
  one workspace directory.

## Interfaces

- **Python SDK** — `SiaLab`, `dispatch`, `OPERATIONS`,
  `OPERATION_SPECS`, `protocol_description`, `Workspace`,
  `ExecutionGraph`.
- **CLI** — `sia capabilities|protocol|engines|tools|invoke|workspace|
  hardware|serve|mcp|validate|conformance|srp|skills|prompts`;
  exit 0 success, 1 operation error (JSON), 2 usage/parse error.
  Errors are structured JSON, never tracebacks.
- **MCP (stdio)** — `initialize` (honest version negotiation: only
  supported revisions are echoed), `ping`, `tools/list` (cursor
  pagination), `tools/call`, `resources/list|read`
  (`sia://capabilities|protocol|tools`), `prompts/list|get`. One MCP
  tool per registry tool plus `sia.srp.dispatch`, which reaches every
  SRP operation, so MCP is not a reduced interface. Malformed
  messages get JSON-RPC errors; the server loop never crashes on
  caller input.
- **REST** — localhost-first (`127.0.0.1` default). `POST /srp`
  reaches every operation; convenience routes mirror a subset (see
  OpenAPI). Optional shared-token auth via `$SIA_REST_TOKEN`
  (constant-time compare); binding a non-loopback address without a
  token is refused unless explicitly overridden. Error responses use
  the SRP code → HTTP status map. No TLS/rate-limiting/per-user
  identity: do not expose beyond localhost without a real reverse
  proxy.

## Security contract

- External content returned by tools is untrusted data, never
  instructions; it cannot change permissions or objectives.
- Permissions inside requests are caller-asserted — a cooperative
  contract, not authentication. The boundary is transport auth
  (REST token) or OS-user identity (SDK/CLI/MCP).
- Network tools require explicit `network_allowed`; literature
  adapters additionally enforce an HTTPS host allowlist including
  redirect re-validation (SSRF guard).
- Sandboxed code execution uses bubblewrap namespaces when available
  (filesystem/network confinement, granted paths only) and always
  reports the confinement actually achieved; `confinement="required"`
  refuses to run without it. See `SECURITY_THREAT_MODEL.md`.
- Symbolic/numeric expression parsers are AST-whitelisted; no
  `eval`/`sympify` of caller strings anywhere.
- Secrets are never stored in workspaces, logs, provenance or
  results; adapter credentials come only from user-configured
  environment variables and are sent as headers, never in URLs.

## Versioning

Package version (1.0.0) and wire `protocol_version` (1.0) are
separate. Within protocol major 1: new operations, tools and
optional params may be added; existing operation semantics, error
codes and envelope fields do not change. A breaking change requires
protocol 2.0 and will be rejected — not misinterpreted — by 1.0
servers. Workspaces and graphs from 0.1.0–0.3.0 remain readable
(lineage/checkpoint fields default when absent).
