"""REST API over stdlib http.server. Local-first; binds 127.0.0.1 by default.
Endpoints mirror SRP operations; see schemas/openapi.json.
"""
from __future__ import annotations

import hmac
import json
import os
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, unquote

from .lab import dispatch, ERROR_CODES

MAX_BODY_BYTES = 10 * 1024 * 1024

# Convenience POST routes; /srp reaches every operation regardless.
_POST_ROUTES = {
    "/workspace/create": "sia.workspace.create",
    "/workspace/open": "sia.workspace.open",
    "/workspace/checkpoint": "sia.workspace.checkpoint",
    "/workspace/restore": "sia.workspace.restore",
    "/workspace/branch": "sia.workspace.branch",
    "/workspace/checkpoints": "sia.workspace.checkpoints",
    "/graph/create": "sia.graph.create",
    "/graph/execute": "sia.graph.execute",
    "/execution/checkpoint": "sia.execution.checkpoint",
    "/execution/resume": "sia.execution.resume",
    "/protocol": "sia.protocol.describe",
}


def make_handler(lab):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        server_version = "SiaREST"
        sys_version = ""
        timeout = 30  # slow-loris: idle sockets do not hang forever

        def _authorized(self):
            """Optional shared-token auth: when $SIA_REST_TOKEN is set,
            every request must carry it (Authorization: Bearer or
            X-Sia-Token). Unset = no auth, which is only appropriate on
            the default 127.0.0.1 bind; permissions inside requests are
            caller-asserted and are NOT an authentication boundary."""
            token = os.environ.get("SIA_REST_TOKEN")
            if not token:
                return True
            supplied = self.headers.get("X-Sia-Token") or ""
            auth = self.headers.get("Authorization") or ""
            if auth.lower().startswith("bearer "):
                supplied = auth[7:]
            # compare as bytes: compare_digest on str raises for
            # non-ASCII input, which would crash the handler thread.
            return hmac.compare_digest(supplied.encode("utf-8", "replace"),
                                       token.encode("utf-8"))

        def _reject_unauthorized(self):
            self._send(401, {"error": {"code": "unauthorized",
                                       "message": "missing or invalid "
                                                  "SIA_REST_TOKEN"}})

        def log_message(self, *args):
            pass

        def _send(self, status, payload):
            body = json.dumps(payload, default=str).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if not self._authorized():
                return self._reject_unauthorized()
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
                    "engine_id": unquote(parsed.path.split("/", 2)[2])}
            elif parsed.path.startswith("/tools/"):
                op, params = "sia.tools.describe", {
                    "tool_id": unquote(parsed.path.split("/", 2)[2])}
            elif parsed.path in routes:
                op, params = routes[parsed.path]
            else:
                return self._send(404, {"error": {"code": "not_found",
                                                  "message": parsed.path}})
            resp = dispatch(lab, op, params)
            self._send(200 if resp["ok"] else _status_for(resp), resp)

        def _method_not_allowed(self):
            self._send(405, {"error": {"code": "validation_error",
                                       "message": "method not allowed; "
                                                  "use GET or POST"}})
        do_PUT = do_PATCH = do_DELETE = _method_not_allowed

        def do_POST(self):
            if not self._authorized():
                return self._reject_unauthorized()
            parsed = urlparse(self.path)
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                return self._send(400, {"error": {
                    "code": "parse_error",
                    "message": "invalid Content-Length"}})
            if length < 0 or length > MAX_BODY_BYTES:
                # drain a bounded amount so well-behaved clients get the
                # 413 instead of a broken pipe; beyond that, close.
                if 0 < length <= 64 * 1024 * 1024:
                    remaining = length
                    while remaining > 0:
                        chunk = self.rfile.read(min(remaining, 65536))
                        if not chunk:
                            break
                        remaining -= len(chunk)
                else:
                    self.close_connection = True
                return self._send(413, {"error": {
                    "code": "payload_too_large",
                    "message": f"body exceeds {MAX_BODY_BYTES} bytes"}})
            raw = self.rfile.read(length) if length else b"{}"
            try:
                body = json.loads(raw or b"{}")
            except json.JSONDecodeError:
                return self._send(400, {"error": {"code": "parse_error",
                                                  "message": "invalid JSON"}})
            if not isinstance(body, dict):
                return self._send(400, {"error": {
                    "code": "validation_error",
                    "message": "request body must be a JSON object"}})
            if parsed.path == "/srp":
                resp = dispatch(lab, body.get("operation", ""),
                                body.get("params", {}),
                                body.get("protocol_version"),
                                request_id=body.get("request_id"))
            elif parsed.path == "/invoke":
                resp = dispatch(lab, "sia.tools.invoke", body)
            elif parsed.path == "/validate":
                resp = dispatch(lab, "sia.validation.run", body)
            elif parsed.path in _POST_ROUTES:
                resp = dispatch(lab, _POST_ROUTES[parsed.path], body)
            else:
                return self._send(404, {"error": {"code": "not_found",
                                                  "message": parsed.path}})
            self._send(200 if resp["ok"] else 400, resp)

    return Handler


class _BoundedServer(ThreadingHTTPServer):
    """Cap concurrent handler threads so a connection flood cannot
    exhaust threads/memory; excess connections wait in the backlog."""
    daemon_threads = True
    _semaphore = None

    def get_request(self):
        request, addr = super().get_request()
        # Small JSON responses + Nagle/delayed-ACK interaction capped
        # keep-alive throughput at ~24 req/s on localhost (measured);
        # NODELAY removes the artificial 40 ms stall.
        try:
            request.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except OSError:
            pass
        return request, addr

    def process_request(self, request, client_address):
        if self._semaphore is None:
            import threading
            self._semaphore = threading.BoundedSemaphore(32)
        self._semaphore.acquire()
        try:
            super().process_request(request, client_address)
        except Exception:
            self._semaphore.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            if self._semaphore is not None:
                self._semaphore.release()


def serve(lab, host="127.0.0.1", port=8765, allow_unauthenticated_remote=False):
    loopback = host in ("127.0.0.1", "localhost", "::1")
    if not loopback and not os.environ.get("SIA_REST_TOKEN") \
            and not allow_unauthenticated_remote:
        raise ValueError(
            "refusing to bind a non-loopback address without "
            "$SIA_REST_TOKEN set; set the token or pass "
            "allow_unauthenticated_remote=True explicitly (the REST "
            "API can invoke tools, including sandboxed code execution)")
    server = _BoundedServer((host, port), make_handler(lab))
    print(f"Sia REST API on http://{host}:{port} (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()
    return server
