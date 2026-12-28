"""REST API over stdlib http.server. Local-first; binds 127.0.0.1 by default.
Endpoints mirror SRP operations; see schemas/openapi.json.
"""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

from .lab import dispatch


def make_handler(lab):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):
            pass

        def _send(self, status, payload):
            body = json.dumps(payload, default=str).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            parsed = urlparse(self.path)
            qs = {k: v[0] for k, v in parse_qs(parsed.query).items()}
            routes = {
                "/health": ("sia.capabilities.list", {}),
                "/capabilities": ("sia.capabilities.list", {}),
                "/engines": ("sia.engines.list", {}),
                "/tools": ("sia.tools.list",
                           {"engine": qs.get("engine")} if qs.get("engine") else {}),
                "/skills": ("sia.skills.list", {}),
                "/prompts": ("sia.prompts.list", {}),
                "/resources": ("sia.resources.inspect", {}),
            }
            if parsed.path.startswith("/engines/"):
                op, params = "sia.engines.describe", {
                    "engine_id": parsed.path.split("/", 2)[2]}
            elif parsed.path.startswith("/tools/"):
                op, params = "sia.tools.describe", {
                    "tool_id": parsed.path.split("/", 2)[2]}
            elif parsed.path in routes:
                op, params = routes[parsed.path]
            else:
                return self._send(404, {"error": {"code": "not_found",
                                                  "message": parsed.path}})
            resp = dispatch(lab, op, params)
            self._send(200 if resp["ok"] else 400, resp)

        def do_POST(self):
            parsed = urlparse(self.path)
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b"{}"
            try:
                body = json.loads(raw or b"{}")
            except json.JSONDecodeError:
                return self._send(400, {"error": {"code": "parse_error",
                                                  "message": "invalid JSON"}})
            if parsed.path == "/srp":
                resp = dispatch(lab, body.get("operation", ""),
                                body.get("params", {}),
                                body.get("protocol_version"))
            elif parsed.path == "/invoke":
                resp = dispatch(lab, "sia.tools.invoke", body)
            elif parsed.path == "/validate":
                resp = dispatch(lab, "sia.validation.run", body)
            else:
                return self._send(404, {"error": {"code": "not_found",
                                                  "message": parsed.path}})
            self._send(200 if resp["ok"] else 400, resp)

    return Handler


def serve(lab, host="127.0.0.1", port=8765):
    server = ThreadingHTTPServer((host, port), make_handler(lab))
    print(f"Sia REST API on http://{host}:{port} (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()
    return server
