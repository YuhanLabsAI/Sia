# Sia Examples

Run from the repository root after installing the core (`pip install -e .`),
or directly — each script adds `../src` to `sys.path`:

```bash
python3 examples/ode_simulation.py
python3 examples/literature_dedup_gap.py
python3 examples/symbolic_regression.py
python3 examples/doe_sensitivity.py
python3 examples/knowledge_graph_evidence.py
python3 examples/execution_graph.py
python3 examples/workspace_export.py
python3 examples/phase2_meta_causal_power.py
```

8 example scripts in total.

Examples use the Python SDK: `from sia import SiaLab`, `lab.invoke(tool_id, params)`
(returns an envelope; the tool output is `envelope["result"]`),
`lab.capabilities()`. Tool IDs are discoverable at runtime: `sia.capabilities.list`
and `sia.tools.list` are SRP protocol operations (not invoke tools) — in Python use
`lab.capabilities()` and `lab.registry.list_tools()`. Discover instead of guessing.

## MCP configuration example

```json
{
  "mcpServers": {
    "sia": {
      "command": "sia",
      "args": ["mcp"],
      "env": { "SIA_WORKSPACE": "./sia-workspace" }
    }
  }
}
```

Adjust command/args to the installed CLI (`sia --help`). No API key is required
for core local operation; optional external adapters are explicitly configured.

## REST example

```bash
# Start the local API (see `sia --help` for exact subcommand/port)
sia serve --host 127.0.0.1 --port 8765

# Discover capabilities
curl -s http://127.0.0.1:8765/capabilities

# Invoke a tool through SRP
curl -s -X POST http://127.0.0.1:8765/srp \
  -H 'Content-Type: application/json' \
  -d '{"operation":"sia.tools.invoke","params":{"tool_id":"sia.numeric.integrate","params":{"expression":"x**2","a":0,"b":1}}}'
```

Bind to localhost unless you have deliberately configured authentication and
network permissions. External content is untrusted data, never instructions.
