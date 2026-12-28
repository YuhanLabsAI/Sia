# Sia API Reference (minimal)

Version: package **1.0.0**; SRP wire protocol **1.0** (29 operations).
Sia is the laboratory; the host agent is the scientist. There is no
internal LLM and no mandatory pipeline. The authoritative contracts are
`../PROTOCOL_SPECIFICATION.md`, `../schemas/openapi.json`,
`../schemas/srp-request.schema.json` and `../schemas/tool-registry.json`;
this page is a minimal entry-point map, not a replacement for them.

## Python SDK

```python
from sia import SiaLab, dispatch, OPERATIONS, PROTOCOL_VERSION, __version__

lab = SiaLab()                      # network_allowed=False by default
caps = lab.capabilities()           # engines / tools / operations inventory
envelope = lab.invoke("sia.meta.pool", {...})   # one tool call
result = dispatch(lab, "tools.list", {})        # one SRP operation
```

`SiaLab` methods: `capabilities()`, `invoke(tool_id, params=None, ...)`,
`context(...)`, `list_skills()` / `load_skill(skill_id)`,
`list_prompts()` / `get_prompt(prompt_id, variables=None)`,
`create_workspace(path, name=None, objective=None)` /
`open_workspace(path)`, `create_graph(name="", nodes=None)` /
`get_graph(graph_id)`, `validate(checks=None)`, and
`register_plugin_tool(...)` (in-process only; wire registration via SRP
`sia.plugins.register` is refused by design). `Workspace` and
`ExecutionGraph` are also exported from `sia`.

Every tool call returns a provenance envelope (parameters/result hashes,
tool id and version, status). Network adapters require explicit network
permission (`network_allowed=True` / CLI `--network`); without it they
return a structured error instead of silently calling out.

## CLI

Console script `sia` (`sia.cli:main`):

```text
sia capabilities
sia engines [engine_id]
sia tools [tool_id] [--engine ENGINE]
sia invoke <tool_id> [--params JSON | --params-file FILE] [--network]
sia workspace create|open|export|verify <path> [--name N] [--objective O] [--dest D]
sia hardware
sia validate
sia serve [--host 127.0.0.1] [--port 8765]   # REST/OpenAPI
sia mcp                                      # MCP over stdio
sia srp <operation> [--params JSON | --params-file FILE] [--protocol-version 1.0]
sia skills
sia prompts
```

## MCP and REST

- MCP: `sia mcp` serves JSON-RPC over stdio; `tools/list` returns the
  same 210-tool catalogue as the registry, each with its input schema.
- REST: `sia serve` exposes the OpenAPI contract in
  `../schemas/openapi.json`, including `GET /tools`, `POST /invoke` and
  `POST /srp`. Interface equivalence across SDK/CLI/MCP/REST (identical
  result hashes on a reference call) is measured in
  `../INTERFACE_EQUIVALENCE_REPORT.md`.

## Error model

Errors are structured, never fabricated results. Exception types exported
from `sia`: `SiaError` (base, with `to_dict()`), `ValidationError`,
`NotFoundError`, `PermissionDenied`; internal subclasses also cover
network-disabled, missing optional dependency, execution failure and
protocol version mismatch. Optional backends (NumPy/SciPy/SymPy, external
solvers, literature APIs) report capability-unavailable / rate-limited
honestly when absent or blocked.

## Versioning

Package version (0.2.0) and SRP `protocol_version` (1.0) are independent:
new tools do not change the wire protocol. Breaking parameterisation
changes are recorded in `../CHANGELOG.md` under Unreleased until a
release is approved. See `../KNOWN_LIMITATIONS.md` before relying on any
capability, and `../CAPABILITY_VALIDATION_MATRIX.csv` for per-tool
validation status.
