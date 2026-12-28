#!/usr/bin/env python3
"""Regenerate every machine-readable schema from the live registry.

Single source of truth: sia.lab.OPERATION_SPECS + the tool registry.
Run after changing operations/tools; CI/tests assert the committed
schemas match the live registry, so drift fails loudly instead of
shipping stale contracts.

    PYTHONPATH=src python3 scripts/regenerate_schemas.py
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

from sia import SiaLab, OPERATIONS, __version__  # noqa: E402
from sia.lab import protocol_description, ERROR_CODES  # noqa: E402

SCHEMAS = os.path.join(ROOT, "schemas")


def write(name, payload):
    path = os.path.join(SCHEMAS, name)
    with open(path, "w") as fh:
        json.dump(payload, fh, indent=2)
        fh.write("\n")
    print("wrote", path)


def main():
    lab = SiaLab(root=ROOT)
    tools = lab.registry.list_tools()
    engines = lab.registry.list_engines()
    os.makedirs(SCHEMAS, exist_ok=True)

    write("srp-request.schema.json", {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "SRP 1.0 request",
        "type": "object",
        "required": ["operation"],
        "additionalProperties": False,
        "properties": {
            "operation": {"enum": sorted(OPERATIONS)},
            "params": {"type": "object",
                       "description": "Per-operation schema: see "
                                      "srp-operations.json"},
            "protocol_version": {
                "type": "string", "pattern": "^[0-9]+(\\.[0-9]+)?$",
                "description": "SRP wire version; same major accepted, "
                               "different major rejected "
                               "(version_mismatch)"},
            "request_id": {"type": "string", "maxLength": 128,
                           "description": "Echoed in the response; "
                                          "server-generated if absent"},
        },
        "description": f"SRP 1.0 request: {len(OPERATIONS)} operations "
                       f"(package {__version__}).",
    })

    write("srp-response.schema.json", {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "SRP 1.0 response envelope",
        "type": "object",
        "required": ["ok", "operation", "protocol_version",
                     "request_id", "duration_s"],
        "properties": {
            "ok": {"type": "boolean"},
            "operation": {"type": ["string", "null"]},
            "protocol_version": {"const": "1.0"},
            "request_id": {"type": "string"},
            "duration_s": {"type": "number", "minimum": 0},
            "result": {"description": "Present iff ok. Strict JSON: "
                                      "non-finite numbers are encoded "
                                      "as {\"$nonfinite\": ...}"},
            "error": {
                "type": "object",
                "required": ["code", "message", "details"],
                "properties": {
                    "code": {"enum": sorted(ERROR_CODES)},
                    "message": {"type": "string"},
                    "details": {"type": "object"}}},
        },
        "description": "Exactly one of result/error is present.",
    })

    write("srp-operations.json", protocol_description(lab))

    write("tool-registry.json", {
        "title": "Sia tool registry snapshot",
        "version": __version__,
        "protocol_version": "1.0",
        "generated_from": "scripts/regenerate_schemas.py from the "
                          "live registry",
        "counts": {"engines": len(engines), "tools": len(tools),
                   "srp_operations": len(OPERATIONS)},
        "note": "Engine/tool 'version' fields match the package "
                "version; the SRP wire protocol_version is separate "
                "(1.0).",
        "engines": engines,
        "tools": tools,
    })

    # OpenAPI: update in place so hand-written path docs survive.
    openapi_path = os.path.join(SCHEMAS, "openapi.json")
    with open(openapi_path) as fh:
        api = json.load(fh)
    api["info"]["version"] = __version__
    api["info"]["description"] = (
        "Agent-operated scientific laboratory. Repository: "
        "https://github.com/YuhanLabsAI/Sia. SRP wire "
        "protocol_version 1.0; POST /srp reaches every operation, "
        "convenience routes mirror a subset. Local-first: binds "
        "127.0.0.1 by default; set $SIA_REST_TOKEN before any "
        "non-loopback bind (enforced).")
    api["info"]["x-sia-counts"] = {
        "engines": len(engines), "tools": len(tools),
        "srp_operations": len(OPERATIONS)}
    schemas = api["components"]["schemas"]
    schemas["InvokeRequest"]["properties"]["tool_id"]["enum"] = \
        sorted(t["id"] for t in tools)
    schemas["SrpRequest"] = {
        "type": "object", "required": ["operation"],
        "additionalProperties": False,
        "properties": {
            "operation": {"type": "string",
                          "enum": sorted(OPERATIONS)},
            "params": {"type": "object"},
            "protocol_version": {"type": "string",
                                 "pattern": "^[0-9]+(\\.[0-9]+)?$"},
            "request_id": {"type": "string", "maxLength": 128}}}
    schemas["SrpEnvelope"] = {
        "type": "object",
        "required": ["ok", "operation", "protocol_version",
                     "request_id", "duration_s"],
        "properties": {
            "ok": {"type": "boolean"},
            "operation": {"type": ["string", "null"]},
            "protocol_version": {"type": "string"},
            "request_id": {"type": "string"},
            "duration_s": {"type": "number"},
            "result": {},
            "error": {"type": "object",
                      "properties": {
                          "code": {"type": "string",
                                   "enum": sorted(ERROR_CODES)},
                          "message": {"type": "string"},
                          "details": {"type": "object"}}}}}
    # Convenience POST routes added in 1.0.
    for route, op in (("/workspace/checkpoint",
                       "sia.workspace.checkpoint"),
                      ("/workspace/restore", "sia.workspace.restore"),
                      ("/workspace/branch", "sia.workspace.branch"),
                      ("/workspace/checkpoints",
                       "sia.workspace.checkpoints"),
                      ("/protocol", "sia.protocol.describe")):
        api["paths"].setdefault(route, {"post": {
            "operationId": op.replace(".", "_"),
            "summary": f"Convenience route for SRP {op} "
                       "(params object as body)",
            "requestBody": {"required": True, "content": {
                "application/json": {"schema": {"type": "object"}}}},
            "responses": {"200": {"description": "SRP envelope"},
                          "400": {"description": "structured error"}}}})
    with open(openapi_path, "w") as fh:
        json.dump(api, fh, indent=2)
        fh.write("\n")
    print("wrote", openapi_path)
    print(f"engines={len(engines)} tools={len(tools)} "
          f"operations={len(OPERATIONS)} version={__version__}")


if __name__ == "__main__":
    main()
