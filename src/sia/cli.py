"""Sia CLI: capabilities|protocol|engines|tools|invoke|workspace|graph|
hardware|serve|mcp|validate|conformance|srp|skills|prompts

Exit codes: 0 success, 1 operation error (structured JSON on stdout),
2 usage/parse error. Errors are JSON, never tracebacks.
"""
from __future__ import annotations

import argparse
import json
import sys

from .errors import SiaError
from .lab import SiaLab, dispatch, __version__


def _print(payload):
    print(json.dumps(payload, indent=2, default=str, ensure_ascii=False))


def _fail(exc):
    if isinstance(exc, SiaError):
        _print(exc.to_dict())
        return 1
    if isinstance(exc, (OSError, json.JSONDecodeError)):
        _print({"error": {"code": "parse_error", "message": str(exc)}})
        return 2
    _print({"error": {"code": "internal_error",
                      "message": f"{type(exc).__name__}: {exc}"}})
    return 1


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="sia",
        description="Sia Research Lab — the laboratory for AI-agent "
                    "scientists. https://github.com/YuhanLabsAI/Sia")
    parser.add_argument("--version", action="version",
                        version=f"sia-research {__version__} (SRP 1.0)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("capabilities")
    sub.add_parser("protocol", help="print the SRP 1.0 contract")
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
    p.add_argument("action", choices=[
        "create", "open", "export", "verify", "checkpoint", "restore",
        "branch", "checkpoints"])
    p.add_argument("path")
    p.add_argument("--name"); p.add_argument("--objective")
    p.add_argument("--dest"); p.add_argument("--label")
    p.add_argument("--checkpoint-id")
    p.add_argument("--branch-name")
    sub.add_parser("hardware")
    sub.add_parser("validate")
    sub.add_parser("conformance",
                   help="run the SRP 1.0 conformance suite")
    p = sub.add_parser("serve"); p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--allow-unauthenticated-remote", action="store_true",
                   help="bind non-loopback without $SIA_REST_TOKEN "
                        "(explicit, unsafe: tool invocation is exposed)")
    sub.add_parser("mcp")
    p = sub.add_parser("srp"); p.add_argument("operation")
    p.add_argument("--params", default="{}")
    p.add_argument("--params-file",
                   help="read params JSON from a file (large payloads)")
    p.add_argument("--protocol-version", default=None,
                   help="SRP protocol version to negotiate (e.g. 1.0)")
    p.add_argument("--request-id", default=None)
    sub.add_parser("skills")
    sub.add_parser("prompts")

    args = parser.parse_args(argv)
    lab = SiaLab()

    def load_params():
        raw = args.params
        if getattr(args, "params_file", None):
            with open(args.params_file) as fh:
                raw = fh.read()
        parsed = json.loads(raw)
        if not isinstance(parsed, dict):
            raise ValueError("params must be a JSON object")
        return parsed

    try:
        if args.command == "capabilities":
            _print(lab.capabilities())
        elif args.command == "protocol":
            from .lab import protocol_description
            _print(protocol_description(lab))
        elif args.command == "engines":
            _print(lab.registry.describe_engine(args.engine_id)
                   if args.engine_id
                   else {"engines": lab.registry.list_engines()})
        elif args.command == "tools":
            _print(lab.registry.describe_tool(args.tool_id) if args.tool_id
                   else {"tools": lab.registry.list_tools(args.engine)})
        elif args.command == "invoke":
            _print(lab.invoke(args.tool_id, load_params(),
                              network_allowed=args.network))
        elif args.command == "workspace":
            if args.action == "create":
                _print(lab.create_workspace(args.path, args.name,
                                            args.objective))
            elif args.action == "open":
                _print(lab.open_workspace(args.path))
            elif args.action == "export":
                lab.open_workspace(args.path)
                _print(lab.workspace.export_zip(
                    args.dest or (args.path + ".zip")))
            elif args.action == "verify":
                lab.open_workspace(args.path)
                _print(lab.workspace.verify_artifacts())
            elif args.action == "checkpoint":
                lab.open_workspace(args.path)
                _print(lab.checkpoint_workspace(args.label))
            elif args.action == "restore":
                if not args.checkpoint_id:
                    parser.error("workspace restore needs --checkpoint-id")
                lab.open_workspace(args.path)
                _print(lab.restore_workspace(args.checkpoint_id))
            elif args.action == "branch":
                if not args.branch_name:
                    parser.error("workspace branch needs --branch-name")
                lab.open_workspace(args.path)
                _print(lab.branch_workspace(args.branch_name, args.dest,
                                            args.checkpoint_id))
            elif args.action == "checkpoints":
                lab.open_workspace(args.path)
                _print(lab.list_checkpoints())
        elif args.command == "hardware":
            _print(lab.invoke("sia.hardware.discover", {})["result"])
        elif args.command == "validate":
            report = lab.validate()
            _print(report)
            return 0 if report["all_passed"] else 1
        elif args.command == "conformance":
            from .conformance import run_conformance
            report = run_conformance(lab)
            _print(report)
            return 0 if report["all_passed"] else 1
        elif args.command == "serve":
            from .api import serve
            serve(lab, args.host, args.port,
                  allow_unauthenticated_remote=
                  args.allow_unauthenticated_remote)
        elif args.command == "mcp":
            from .mcp import serve_stdio
            serve_stdio(lab)
        elif args.command == "srp":
            resp = dispatch(lab, args.operation, load_params(),
                            protocol_version=args.protocol_version,
                            request_id=args.request_id)
            _print(resp)
            return 0 if resp["ok"] else 1
        elif args.command == "skills":
            _print(lab.list_skills())
        elif args.command == "prompts":
            _print(lab.list_prompts())
    except SystemExit:
        raise
    except Exception as e:
        return _fail(e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
