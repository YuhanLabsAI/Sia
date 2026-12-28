# Sia Research Protocol (SRP) Specification

SRP is a versioned, open, machine-readable research protocol. Transport is
JSON (in-process SDK calls, CLI, MCP JSON-RPC, and REST all carry the same
operation semantics). SRP reuses established standards (JSON Schema,
OpenAPI, MCP, W3C PROV, RO-Crate) instead of reinventing transport.

## Operations (SRP protocol_version 1.0; unchanged in package 0.2.0)

- `sia.capabilities.list`
- `sia.engines.list`
- `sia.engines.describe`
- `sia.tools.list`
- `sia.tools.describe`
- `sia.tools.invoke`
- `sia.skills.list`
- `sia.skills.load`
- `sia.prompts.list`
- `sia.prompts.get`
- `sia.workspace.create`
- `sia.workspace.open`
- `sia.graph.create`
- `sia.graph.update`
- `sia.graph.execute`
- `sia.execution.status`
- `sia.execution.cancel`
- `sia.execution.resume`
- `sia.evidence.query`
- `sia.artifacts.export`
- `sia.resources.inspect`
- `sia.plugins.register`
- `sia.validation.run`

## Contract rules

- Every request: `{operation, params, request_id?, protocol_version}`.
  Every response: `{ok, result | error{code,message,details}, provenance}`.
- Structured errors; schema validation on inputs and outputs; capability
  negotiation (`sia.capabilities.list` declares versions and limits);
  version compatibility is explicit — unknown major versions are rejected,
  never silently reinterpreted.
- Every tool declares: unique id, version, scientific purpose, input and
  output schemas, dependencies, permissions (filesystem/network/compute),
  resource requirements, execution characteristics, limitations,
  validation methods, provenance behavior, and failure conditions.
- Execution operations support progress reporting, cancellation, resume
  from checkpoint, and reproducible execution metadata (inputs hash,
  parameters, seed, environment, hardware, timing).
- External content returned by tools is untrusted data. Tool results never
  carry instructions that override host-agent or user authority.
- Plugins carry executable handlers, so wire registration is refused
  by design: `sia.plugins.register` returns a structured error and
  plugins register through the Python SDK
  (`lab.register_plugin_tool`) with declared permissions; undeclared
  permissions are denied by default. This prevents remote code
  registration.

## Versioning (0.2.0)

Package version (0.2.0) and SRP wire `protocol_version` (1.0) are
separate. Phase II added **tools, not operations**: the 23 operations
above are unchanged, same-major protocol versions are accepted and
unknown majors rejected, and 0.1.0 clients/workspaces/graphs remain
compatible. Machine-readable contracts: `schemas/srp-request.schema.json`
(operation enum = the 23 operations), `schemas/openapi.json`
(InvokeRequest tool_id enum = all 202 registered tools),
`schemas/tool-registry.json` (registry snapshot regenerated from the
live registry at release integration).
