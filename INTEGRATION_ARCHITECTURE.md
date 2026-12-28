# Integration Architecture

One SRP core, many interfaces — identical semantics everywhere:

- **Python SDK** (`sia` package): in-process, zero mandatory dependencies.
- **CLI** (`sia` command): discovery, invocation, workspace, graph,
  MCP/REST serving; scriptable JSON output.
- **MCP server**: tools (model-controlled), resources (host-controlled
  context), prompts (user-controlled templates) over JSON-RPC stdio;
  protocol-version negotiation required as MCP revisions evolve.
- **REST API + OpenAPI**: local-first binding (127.0.0.1 default); exposing
  it beyond localhost is an explicit user decision with authentication
  responsibility on the operator.
- **JSON Schema contracts** for every tool input/output; **tool registry**
  for discovery; **external tool adapters** for scholarly sources, provers,
  and heavy libraries; **plugin interface** with declared permissions;
  **Agent Skills** (`SKILL.md` progressive disclosure) for skill-based
  hosts.

The host agent uses Sia without any internal Sia language model. Optional
integrations (e.g. Kelmis or other runtimes) are adapters, never mandatory
dependencies. Different host agents using the same tools must get identical
structured results for identical inputs and seeds.

## Phase II interface verification (0.2.0)

Counts verified identical across interfaces at release integration
(`tests/test_phase2_integration.py`): SDK capabilities, CLI
(`capabilities`/`engines`/`hardware`, plus invoking a Phase II tool),
MCP `tools/list` (= registry count, 202), REST/OpenAPI
(`schemas/openapi.json` InvokeRequest enum = all 202 tool ids) and
`schemas/tool-registry.json` (regenerated from the live registry).
SRP remains 23 operations / protocol_version 1.0 on every interface.
Packaging: local sdist/wheel, optional dependency groups
(`numeric`/`symbolic`/`all`), optional CPU-only `Dockerfile`;
not published to PyPI, Docker never required.
