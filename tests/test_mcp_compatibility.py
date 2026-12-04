import http.client
import json
import subprocess
import sys
import threading
import unittest
from unittest.mock import patch

from src.memoryos import mcp_stdio
from src.memoryos.mcp_http import MCPHTTPServer


def message(method, params=None, request_id=1):
    return {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params or {}}


class MCPCompatibilityTests(unittest.TestCase):
    def test_stdio_handshake_and_discovery(self):
        requests = [
            message("initialize", {"protocolVersion": "2024-11-05"}),
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            message("server/discover"),
            message("tools/list"),
        ]
        completed = subprocess.run(
            [sys.executable, "-B", "-m", "src.memoryos.mcp_stdio"],
            input="".join(json.dumps(request) + "\n" for request in requests),
            text=True, capture_output=True, check=True, timeout=10,
        )
        legacy, modern, listed = (json.loads(line)["result"] for line in completed.stdout.splitlines())
        self.assertEqual(legacy["protocolVersion"], "2024-11-05")
        self.assertEqual(modern["supportedVersions"][0], mcp_stdio.MODERN_VERSION)
        self.assertEqual(modern["resultType"], "complete")
        self.assertEqual({tool["name"] for tool in listed["tools"]}, {
            "jupiter_chat", "frank_route", "consensus_review",
        })

    def setUp(self):
        self.token = "test-only-mcp-token-0123456789"
        self.server = MCPHTTPServer(0, self.token)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.close_server)

    def close_server(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def post(self, body, headers=None):
        defaults = {"Content-Type": "application/json", "Authorization": f"Bearer {self.token}"}
        with self.connection() as conn:
            conn.request("POST", "/mcp", json.dumps(body), {**defaults, **(headers or {})})
            reply = conn.getresponse()
            raw = reply.read()
            return reply.status, json.loads(raw) if raw else None

    def connection(self):
        from contextlib import closing
        return closing(http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=5))

    def test_http_legacy_initialize_and_notification(self):
        status, reply = self.post(message("initialize", {"protocolVersion": "2025-11-25"}))
        self.assertEqual((status, reply["result"]["protocolVersion"]), (200, "2025-11-25"))
        self.assertEqual(self.post({"jsonrpc": "2.0", "method": "notifications/initialized"}), (202, None))

    def test_http_modern_success_and_provider_failure(self):
        params = {
            "_meta": {mcp_stdio.PROTOCOL_KEY: mcp_stdio.MODERN_VERSION},
            "name": "jupiter_chat", "arguments": {"prompt": "Test", "target": "studio:frank"},
        }
        headers = {
            "MCP-Protocol-Version": mcp_stdio.MODERN_VERSION,
            "Mcp-Method": "tools/call", "Mcp-Name": "jupiter_chat",
        }
        request = message("tools/call", params)
        with patch.object(mcp_stdio, "_call_jupiter_chat", side_effect=[
            {"content": "Frank replied"}, {"error": "Provider unavailable"},
        ]) as upstream:
            status, good = self.post(request, headers)
            self.assertEqual(status, 200)
            self.assertEqual(good["result"]["resultType"], "complete")
            self.assertFalse(good["result"]["isError"])
            self.assertIn("Frank replied", good["result"]["content"][0]["text"])
            status, failed = self.post(request, headers)
            self.assertEqual(status, 200)
            self.assertTrue(failed["result"]["isError"])
            self.assertIn("Provider unavailable", failed["result"]["content"][0]["text"])
            self.assertEqual(upstream.call_count, 2)
        status, mismatch = self.post(request, {**headers, "Mcp-Name": "wrong"})
        self.assertEqual((status, mismatch["error"]["code"]), (400, -32020))

    def test_http_requires_token_and_rejects_foreign_origin_and_host(self):
        request = message("tools/list")
        self.assertEqual(self.post(request, {"Authorization": "Bearer wrong"}), (401, None))
        self.assertEqual(self.post(request, {"Origin": "https://example.com"}), (403, None))
        self.assertEqual(self.post(request, {"Host": "example.com"}), (403, None))


if __name__ == "__main__":
    unittest.main()
