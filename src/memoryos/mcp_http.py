"""Loopback-only Streamable HTTP transport for the Jupiter Studio MCP tools."""

from __future__ import annotations

import argparse
import hmac
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .mcp_stdio import LEGACY_VERSIONS, MODERN_VERSION, PROTOCOL_KEY, dispatch, rpc_error

MAX_BODY = 1_048_576


class MCPHTTPServer(ThreadingHTTPServer):
    def __init__(self, port: int, token: str):
        if len(token) < 24 or not token.isascii() or any(c.isspace() for c in token):
            raise ValueError("JUPITER_MCP_TOKEN must be at least 24 non-whitespace ASCII characters")
        self.token = token.encode("ascii")
        super().__init__(("127.0.0.1", port), MCPHandler)


class MCPHandler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(15)
        super().setup()

    def _send(self, status, response=None, headers=()):
        payload = json.dumps(response).encode("utf-8") if response is not None else b""
        self.send_response(status)
        if payload:
            self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        for key, value in headers:
            self.send_header(key, value)
        self.end_headers()
        if payload:
            self.wfile.write(payload)

    def _check_access(self):
        if self.path != "/mcp":
            self._send(404)
            return False
        port = self.server.server_port
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        host = self.headers.get("Host")
        origin = self.headers.get("Origin")
        if host not in hosts or (origin is not None and origin != f"http://{host}"):
            self._send(403)
            return False
        scheme, _, token = self.headers.get("Authorization", "").partition(" ")
        if scheme.lower() != "bearer" or not hmac.compare_digest(token.encode("utf-8"), self.server.token):
            self._send(401, headers=(("WWW-Authenticate", "Bearer"),))
            return False
        return True

    def do_POST(self):
        if not self._check_access():
            return
        if self.headers.get_content_type() != "application/json":
            self._send(415)
            return
        try:
            size = int(self.headers.get("Content-Length", ""))
        except ValueError:
            self._send(411)
            return
        if size < 0 or size > MAX_BODY:
            self._send(413)
            return
        try:
            request = json.loads(self.rfile.read(size))
        except (ValueError, UnicodeError):
            self._send(400, rpc_error(None, -32700, "Parse error"))
            return
        if not isinstance(request, dict):
            self._send(400, rpc_error(None, -32600, "Invalid request"))
            return

        header_version = self.headers.get("MCP-Protocol-Version")
        params = request.get("params")
        meta = params.get("_meta") if isinstance(params, dict) else None
        body_version = meta.get(PROTOCOL_KEY) if isinstance(meta, dict) else None
        method = request.get("method")
        name = params.get("name") if isinstance(params, dict) and method == "tools/call" else None
        if body_version is not None or header_version == MODERN_VERSION:
            if (
                body_version is None or header_version != body_version
                or self.headers.get("Mcp-Method") != method
                or self.headers.get("Mcp-Name") != name
            ):
                self._send(400, rpc_error(request.get("id"), -32020, "MCP header mismatch"))
                return
        elif header_version is not None and header_version not in LEGACY_VERSIONS:
            self._send(400, rpc_error(request.get("id"), -32022, "Unsupported protocol version", {
                "supported": [MODERN_VERSION, *LEGACY_VERSIONS], "requested": header_version
            }))
            return
        response = dispatch(request)
        self._send(202 if response is None else 200, response)

    def do_GET(self):
        if self._check_access():
            self._send(405, headers=(("Allow", "POST"),))

    do_DELETE = do_GET


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=7862)
    args = parser.parse_args()
    try:
        server = MCPHTTPServer(args.port, os.environ.get("JUPITER_MCP_TOKEN", ""))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    with server:
        print(f"Jupiter MCP listening at http://127.0.0.1:{server.server_port}/mcp", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
