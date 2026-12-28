"""MCP server over stdio (JSON-RPC 2.0): initialize, tools/list, tools/call,
ping. Implemented with the standard library only; no internal LLM required.
The host agent remains the scientist; MCP only exposes Sia instruments.
"""
from __future__ import annotations

import json
import sys

from .errors import SiaError

SUPPORTED_PROTOCOL_VERSIONS = ("2024-11-05", "2025-03-26", "2025-06-18")
DEFAULT_PROTOCOL_VERSION = "2024-11-05"


def handle_message(lab, msg):
    method = msg.get("method")
    mid = msg.get("id")
    params = msg.get("params") or {}
    try:
        if method == "initialize":
            # Version negotiation: echo the client's version only if we
            # actually support it; otherwise offer our default and let
            # the client decide (never claim an unimplemented revision).
            requested = params.get("protocolVersion")
            negotiated = requested if requested in \
                SUPPORTED_PROTOCOL_VERSIONS else DEFAULT_PROTOCOL_VERSION
            result = {
                "protocolVersion": negotiated,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "sia-research-lab",
                               "version": lab.version},
                "instructions": (
                    "Sia is the laboratory; you are the scientist. Discover "
                    "tools, combine them freely, and keep scientific judgment. "
                    "Network tools require network_allowed=true in arguments "
                    "wrapper _sia_options."),
            }
        elif method == "notifications/initialized":
            return None
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            tools = []
            for t in lab.registry.list_tools():
                tools.append({
                    "name": t["id"], "description": t["purpose"],
                    "inputSchema": t["input_schema"]})
            result = {"tools": tools}
        elif method == "tools/call":
            name = params.get("name")
            if not name or not isinstance(name, str):
                return {"jsonrpc": "2.0", "id": mid,
                        "error": {"code": -32602,
                                  "message": "tools/call requires a "
                                             "string params.name"}}
            args = dict(params.get("arguments") or {})
            options = args.pop("_sia_options", {})
            envelope = lab.invoke(
                name, args,
                network_allowed=bool(options.get("network_allowed", False)))
            result = {
                "content": [{"type": "text",
                             "text": json.dumps(envelope, default=str)}],
                "structuredContent": envelope,
                "isError": False,
            }
        else:
            return {"jsonrpc": "2.0", "id": mid,
                    "error": {"code": -32601,
                              "message": f"method not found: {method}"}}
    except SiaError as e:
        if method == "tools/call":
            return {"jsonrpc": "2.0", "id": mid, "result": {
                "content": [{"type": "text",
                             "text": json.dumps(e.to_dict())}],
                "structuredContent": e.to_dict(),
                "isError": True}}
        return {"jsonrpc": "2.0", "id": mid,
                "error": {"code": -32000, "message": e.message,
                          "data": e.to_dict()}}
    except Exception as e:
        return {"jsonrpc": "2.0", "id": mid,
                "error": {"code": -32603,
                          "message": f"{type(e).__name__}: {e}"}}
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def serve_stdio(lab, stdin=None, stdout=None):
    stdin = stdin or sys.stdin
    stdout = stdout or sys.stdout
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            resp = {"jsonrpc": "2.0", "id": None,
                    "error": {"code": -32700, "message": "parse error"}}
            stdout.write(json.dumps(resp) + "\n"); stdout.flush()
            continue
        resp = handle_message(lab, msg)
        if resp is not None:
            stdout.write(json.dumps(resp, default=str) + "\n")
            stdout.flush()
