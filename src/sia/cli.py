"""Sia CLI: sia capabilities|engines|tools|invoke|workspace|hardware|serve|mcp|validate|srp"""
from __future__ import annotations

import argparse
import json
import sys

from .lab import SiaLab, dispatch


def _print(payload):
    print(json.dumps(payload, indent=2, default=str, ensure_ascii=False))


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="sia",
        description="Sia Research Lab — the laboratory for AI-agent scientists. "
                    "https://github.com/YuhanLabsAI/Sia")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("capabilities")
    p = sub.add_parser("engines"); p.add_argument("engine_id", nargs="?")
    p = sub.add_parser("tools"); p.add_argument("tool_id", nargs="?")
    p.add_argument("--engine")
    p = sub.add_parser("invoke"); p.add_argument("tool_id")
    p.add_argument("--params", default="{}")
    p.add_argument("--params-file",
                   help="read params JSON from a file (large payloads)")
    p.add_argument("--network", action="store_true",
                   help="explicitly allow network adapters")
    p = sub.add_parser("workspace")
    p.add_argument("action", choices=["create", "open", "export", "verify"])
    p.add_argument("path"); p.add_argument("--name"); p.add_argument("--objective")
    p.add_argument("--dest")
    sub.add_parser("hardware")
    sub.add_parser("validate")
    p = sub.add_parser("serve"); p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8765)
    sub.add_parser("mcp")
    p = sub.add_parser("srp"); p.add_argument("operation")
    p.add_argument("--params", default="{}")
    p.add_argument("--params-file",
                   help="read params JSON from a file (large payloads)")
    p.add_argument("--protocol-version", default=None,
                   help="SRP protocol version to negotiate (e.g. 1.0)")
    sub.add_parser("skills")
    sub.add_parser("prompts")

    args = parser.parse_args(argv)
    lab = SiaLab()

    def load_params():
        raw = args.params
        if getattr(args, "params_file", None):
            with open(args.params_file) as fh:
                raw = fh.read()
        return json.loads(raw)

    if args.command == "capabilities":
        _print(lab.capabilities())
    elif args.command == "engines":
        _print(lab.registry.describe_engine(args.engine_id)
               if args.engine_id else {"engines": lab.registry.list_engines()})
    elif args.command == "tools":
        _print(lab.registry.describe_tool(args.tool_id) if args.tool_id
               else {"tools": lab.registry.list_tools(args.engine)})
    elif args.command == "invoke":
        try:
            envelope = lab.invoke(args.tool_id, load_params(),
                                  network_allowed=args.network)
        except Exception as e:
            from .errors import SiaError
            _print(e.to_dict() if isinstance(e, SiaError)
                   else {"error": {"code": "parse_error"
                                   if isinstance(e, (OSError,
                                                     json.JSONDecodeError))
                                   else "internal_error",
                                   "message": str(e)}})
            return 1
        _print(envelope)
    elif args.command == "workspace":
        if args.action == "create":
            _print(lab.create_workspace(args.path, args.name, args.objective))
        elif args.action == "open":
            _print(lab.open_workspace(args.path))
        elif args.action == "export":
            lab.open_workspace(args.path)
            _print(lab.workspace.export_zip(args.dest or (args.path + ".zip")))
        elif args.action == "verify":
            lab.open_workspace(args.path)
            _print(lab.workspace.verify_artifacts())
    elif args.command == "hardware":
        _print(lab.invoke("sia.hardware.discover", {})["result"])
    elif args.command == "validate":
        report = lab.validate()
        _print(report)
        return 0 if report["all_passed"] else 1
    elif args.command == "serve":
        from .api import serve
        serve(lab, args.host, args.port)
    elif args.command == "mcp":
        from .mcp import serve_stdio
        serve_stdio(lab)
    elif args.command == "srp":
        try:
            resp = dispatch(lab, args.operation, load_params(),
                            protocol_version=args.protocol_version)
        except (OSError, json.JSONDecodeError) as e:
            _print({"ok": False, "error": {"code": "parse_error",
                                           "message": str(e)}})
            return 2
        _print(resp)
        return 0 if resp["ok"] else 1
    elif args.command == "skills":
        _print(lab.list_skills())
    elif args.command == "prompts":
        _print(lab.list_prompts())
    return 0


if __name__ == "__main__":
    sys.exit(main())
