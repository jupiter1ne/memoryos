import json
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

from apps import jupiter_studio as js


class TestExtensionOriginAndMedia(unittest.TestCase):
    def test_extension_origin_validation(self) -> None:
        self.assertTrue(js._is_allowed_origin("chrome-extension://abcdefghijklmnopabcdefghijklmnop"))
        self.assertTrue(js._is_allowed_origin("moz-extension://12345678-1234-1234-1234-1234567890ab"))
        self.assertFalse(js._is_allowed_origin("chrome-extension://not-valid-id"))
        self.assertFalse(js._is_allowed_origin("chrome-extension://abcdefghijklmnopabcdefghijklmnop/popup.html"))
        self.assertFalse(js._is_allowed_origin("https://evil.example"))

    def test_media_player_ui_present(self) -> None:
        self.assertIn("stage-btn-media", js.HTML_PAGE)
        self.assertIn("media-player-stage", js.HTML_PAGE)
        self.assertIn("mini-player-bar", js.HTML_PAGE)

    def test_extension_manifest_valid(self) -> None:
        manifest_path = Path(js.REPO_ROOT) / "extension" / "manifest.json"
        self.assertTrue(manifest_path.is_file(), f"Missing {manifest_path}")
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(data["manifest_version"], 3)
        self.assertIn("sidePanel", data["permissions"])
        self.assertIn("contextMenus", data["permissions"])
        self.assertIn("http://127.0.0.1/*", data["host_permissions"])


class TestMediaAndExtensionHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = js.JupiterStudioHTTPServer(("127.0.0.1", 0), js.JupiterStudioHandler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def test_extension_cors_and_media_endpoints(self) -> None:
        ext_origin = "chrome-extension://abcdefghijklmnopabcdefghijklmnop"
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/media/list",
            headers={"Origin": ext_origin, "Sec-Fetch-Site": "cross-site"},
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            self.assertEqual(resp.status, 200)
            self.assertEqual(resp.headers.get("Access-Control-Allow-Origin"), ext_origin)
            payload = json.loads(resp.read().decode("utf-8"))
            self.assertTrue(payload["ok"])
            self.assertIsInstance(payload["items"], list)

        bad_req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/media/list",
            headers={"Origin": "https://evil.example"},
        )
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(bad_req, timeout=5)
        self.assertEqual(ctx.exception.code, 403)

    def test_media_stream_blocks_traversal(self) -> None:
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/media/stream?path=../../etc/passwd"
        )
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req, timeout=5)
        self.assertEqual(ctx.exception.code, 404)

    def test_extension_ingest_send_to_chat(self) -> None:
        ext_origin = "chrome-extension://abcdefghijklmnopabcdefghijklmnop"
        body = json.dumps({
            "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "title": "Test Video",
            "selection": "Verse 1 lyrics",
            "media_meta": {"video_title": "Test Track", "channel": "RJMedia", "timestamp": "0:42"},
            "mode": "send_to_chat",
        }).encode("utf-8")
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/extension/ingest",
            data=body,
            method="POST",
            headers={"Content-Type": "application/json", "Origin": ext_origin},
        )
        with patch.object(js, "_upsert_studio_session") as mock_upsert:
            with urllib.request.urlopen(req, timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                data = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(data["ok"])
                self.assertTrue(data["session_id"].startswith("ext-"))
                self.assertIn("RJMedia", data["prompt"])
                mock_upsert.assert_called_once()

    def test_patterns_list_and_ingest_with_pattern(self) -> None:
        ext_origin = "chrome-extension://abcdefghijklmnopabcdefghijklmnop"
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/patterns/list",
            headers={"Origin": ext_origin},
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            self.assertEqual(resp.status, 200)
            data = json.loads(resp.read().decode("utf-8"))
            self.assertTrue(data["ok"])
            ids = {p["id"] for p in data["patterns"]}
            self.assertIn("adhd_tldr", ids)
            self.assertIn("extract_wisdom", ids)

        body = json.dumps({
            "url": "https://example.com/article",
            "title": "Messy Notes",
            "selection": "Lots of random thoughts",
            "pattern_id": "adhd_tldr",
            "mode": "send_to_chat",
        }).encode("utf-8")
        post_req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/extension/ingest",
            data=body,
            method="POST",
            headers={"Content-Type": "application/json", "Origin": ext_origin},
        )
        with patch.object(js, "_upsert_studio_session"):
            with urllib.request.urlopen(post_req, timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                pdata = json.loads(resp.read().decode("utf-8"))
                self.assertIn("[Pattern: adhd_tldr]", pdata["prompt"])

        bad_body = json.dumps({"pattern_id": "../secret", "prompt": "hi"}).encode("utf-8")
        bad_req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/api/extension/ingest",
            data=bad_body,
            method="POST",
            headers={"Content-Type": "application/json", "Origin": ext_origin},
        )
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(bad_req, timeout=5)
        self.assertEqual(ctx.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
