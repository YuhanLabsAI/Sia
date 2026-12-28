"""MCP server over stdio (JSON-RPC 2.0): initialize, ping, tools/list,
tools/call, resources/list, resources/read, prompts/list, prompts/get.
Standard library only; no internal LLM required. The host agent remains
the scientist; MCP only exposes Sia instruments.

Equivalence: besides one MCP tool per registry tool, ``sia.srp.dispatch``
reaches every SRP operation (workspace/graph/protocol/...), so MCP is
not a reduced interface. Malformed messages get JSON-RPC errors, never
a crashed server loop.
"""
from __future__ import annotations

import json
import sys

from .errors import SiaError
from .lab import dispatch as srp_dispatch

SUPPORTED_PROTOCOL_VERSIONS = ("2024-11-05", "2025-03-26", "2025-06-18")
DEFAULT_PROTOCOL_VERSION = "2024-11-05"
_PAGE_SIZE = 500  # whole catalogue in one page; cursor still honoured

_SRP_TOOL = {
    "name": "sia.srp.dispatch",
    "description": "Dispatch any SRP 1.0 operation (capabilities, "
                   "workspace checkpoint/restore/branch, execution "
                   "graphs, evidence, validation, protocol contract). "
                   "Arguments: {operation, params, protocol_version?, "
                   "request_id?}.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "operation": {"type": "string"},
            "params": {"type": "object"},
            "protocol_version": {"type": "string"},
            "request_id": {"type": "string"}},
        "required": ["operation"]},
}

_RESOURCES = [
    {"uri": "sia://capabilities", "name": "Sia capabilities",
     "description": "Toolkit/protocol capabilities, limits, operations",
     "mimeType": "application/json"},
    {"uri": "sia://protocol", "name": "SRP 1.0 protocol contract",
     "description": "Machine-readable operation contracts and error codes",
     "mimeType": "application/json"},
    {"uri": "sia://tools", "name": "Sia tool catalogue",
     "description": "All registered tools with schemas and limitations",
     "mimeType": "application/json"},
]


def _err(mid, code, message, data=None):
    out = {"jsonrpc": "2.0", "id": mid,
           "error": {"code": code, "message": message}}
    if data is not None:
        out["error"]["data"] = data
    return out


def _tool_result(mid, payload, is_error=False):
    return {"jsonrpc": "2.0", "id": mid, "result": {
        "content": [{"type": "text",
                     "text": json.dumps(payload, default=str)}],
        "structuredContent": payload, "isError": is_error}}


def handle_message(lab, msg):
    if isinstance(msg, list):  # JSON-RPC batch (older MCP clients)
        if not msg:
            return _err(None, -32600, "empty batch")
        replies = [r for r in (handle_message(lab, m) for m in msg)
                   if r is not None]
        return replies or None
    if not isinstance(msg, dict):
        return _err(None, -32600, "request must be a JSON object")
    method = msg.get("method")
    mid = msg.get("id")
    params = msg.get("params") or {}
    if not isinstance(params, dict):
        return _err(mid, -32602, "params must be an object")
    is_notification = "id" not in msg
    try:
        if method == "initialize":
            requested = params.get("protocolVersion")
            negotiated = requested if requested in \
                SUPPORTED_PROTOCOL_VERSIONS else DEFAULT_PROTOCOL_VERSION
            result = {
                "protocolVersion": negotiated,
                "capabilities": {"tools": {"listChanged": False},
                                 "resources": {"listChanged": False},
                                 "prompts": {"listChanged": False}},
                "serverInfo": {"name": "sia-research-lab",
                               "version": lab.version},
                "instructions": (
                    "Sia is the laboratory; you are the scientist. "
                    "Discover tools, combine them freely, and keep "
                    "scientific judgment. Network tools require "
                    "network_allowed=true in arguments wrapper "
                    "_sia_options. sia.srp.dispatch reaches every SRP "
                    "operation (workspaces, graphs, checkpoints)."),
            }
        elif method in ("notifications/initialized",
                        "notifications/cancelled") or is_notification:
            return None
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            tools = [{"name": t["id"], "description": t["purpose"],
                      "inputSchema": t["input_schema"]}
                     for t in lab.registry.list_tools()]
            tools.append(_SRP_TOOL)
            cursor = params.get("cursor")
            start = 0
            if cursor is not None:
                try:
                    start = int(cursor)
                    if not 0 <= start <= len(tools):
                        raise ValueError
                except (TypeError, ValueError):
                    return _err(mid, -32602, "invalid cursor")
            page = tools[start:start + _PAGE_SIZE]
            result = {"tools": page}
            if start + _PAGE_SIZE < len(tools):
                result["nextCursor"] = str(start + _PAGE_SIZE)
        elif method == "tools/call":
            name = params.get("name")
            if not name or not isinstance(name, str):
                return _err(mid, -32602,
                            "tools/call requires a string params.name")
            args = params.get("arguments") or {}
            if not isinstance(args, dict):
                return _err(mid, -32602, "arguments must be an object")
            args = dict(args)
            options = args.pop("_sia_options", {})
            if not isinstance(options, dict):
                return _err(mid, -32602, "_sia_options must be an object")
            if name == "sia.srp.dispatch":
                resp = srp_dispatch(
                    lab, args.get("operation"), args.get("params", {}),
                    args.get("protocol_version"),
                    request_id=args.get("request_id"))
                return _tool_result(mid, resp, is_error=not resp["ok"])
            envelope = lab.invoke(
                name, args,
                network_allowed=bool(options.get("network_allowed", False)))
            return _tool_result(mid, envelope)
        elif method == "resources/list":
            result = {"resources": _RESOURCES}
        elif method == "resources/read":
            uri = params.get("uri")
            if uri == "sia://capabilities":
                payload = lab.capabilities()
            elif uri == "sia://protocol":
                from .lab import protocol_description
                payload = protocol_description(lab)
            elif uri == "sia://tools":
                payload = {"tools": lab.registry.list_tools()}
            else:
                return _err(mid, -32002, f"resource not found: {uri}")
            result = {"contents": [{
                "uri": uri, "mimeType": "application/json",
                "text": json.dumps(payload, default=str)}]}
        elif method == "prompts/list":
            prompts = []
            for p in lab.list_prompts()["prompts"]:
                prompts.append({"name": p["id"],
                                "description": "Sia research prompt "
                                               "(optional, adaptable)"})
            result = {"prompts": prompts}
        elif method == "prompts/get":
            name = params.get("name")
            if not name or not isinstance(name, str):
                return _err(mid, -32602, "prompts/get requires params.name")
            variables = params.get("arguments") or {}
            if not isinstance(variables, dict):
                return _err(mid, -32602, "arguments must be an object")
            got = lab.get_prompt(name, variables)
            result = {"description": "Sia research prompt",
                      "messages": [{"role": "user", "content": {
                          "type": "text", "text": got["content"]}}]}
        else:
            return _err(mid, -32601, f"method not found: {method}")
    except SiaError as e:
        if method == "tools/call":
            return _tool_result(mid, e.to_dict(), is_error=True)
        return _err(mid, -32000, e.message, data=e.to_dict())
    except Exception as e:
        return _err(mid, -32603, f"{type(e).__name__}: {e}")
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def serve_stdio(lab, stdin=None, stdout=None):
    stdin = stdin or sys.stdin
    stdout = stdout or sys.stdout
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        if len(line) > 16 * 1024 * 1024:
            resp = _err(None, -32600, "message exceeds 16 MiB cap")
            stdout.write(json.dumps(resp) + "\n"); stdout.flush()
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            resp = _err(None, -32700, "parse error")
            stdout.write(json.dumps(resp) + "\n"); stdout.flush()
            continue
        resp = handle_message(lab, msg)
        if resp is not None:
            stdout.write(json.dumps(resp, default=str) + "\n")
            stdout.flush()
