"""Unit & live HTTP tests for Gateway Prompt Cache, 429 Cooldown Ring & Anthropic /v1/messages (v2.3.0)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.memoryos.gateway_cache import (
    FailoverAuditLog,
    GatewayPromptCache,
    ProviderCooldownRing,
    parse_retry_after_seconds,
)
from tests.test_jupiter_studio import LiveStudioServerMixin


class TestGatewayCacheAndCooldownUnit(unittest.TestCase):
    def test_prompt_cache_hit_ttl_expiry_eviction_and_clear(self) -> None:
        now = [1000.0]

        def clock() -> float:
            return now[0]

        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "gw_cache.sqlite"
            cache = GatewayPromptCache(db_path=db, max_entries=10, default_ttl_s=30.0, clock=clock)
            self.assertIsNone(cache.get("auto:d3", "hello world"))

            cache.put("auto:d3", "hello world", "cached response body", "Gemma-4-31B-IT", "AMD Token Lab")
            hit = cache.get("auto:d3", "hello world")
            self.assertIsNotNone(hit)
            self.assertEqual(hit["content"], "cached response body")
            self.assertEqual(hit["hit_count"], 1)

            # Advance clock past TTL -> must expire cleanly
            now[0] += 35.0
            self.assertIsNone(cache.get("auto:d3", "hello world"))

            # Capacity eviction when > max_entries (minimum bound is 10)
            for i in range(14):
                now[0] += 1.0
                cache.put("auto:d3", f"prompt-{i}", f"ans-{i}", "M", "P", ttl_s=120.0)
            stats = cache.stats()
            self.assertLessEqual(stats["entries"], 10)
            self.assertIsNone(cache.get("auto:d3", "prompt-0"))
            self.assertIsNotNone(cache.get("auto:d3", "prompt-13"))

            cleared = cache.clear()
            self.assertGreaterEqual(cleared, 1)
            self.assertEqual(cache.stats()["entries"], 0)

    def test_retry_after_parser_and_cooldown_ring(self) -> None:
        self.assertEqual(parse_retry_after_seconds("42"), 42.0)
        self.assertEqual(parse_retry_after_seconds("0"), 1.0)
        self.assertEqual(parse_retry_after_seconds("", default_s=60.0), 60.0)
        self.assertGreaterEqual(parse_retry_after_seconds("99999", max_s=3600.0), 3600.0)

        now = [10.0]
        ring = ProviderCooldownRing(clock=lambda: now[0])
        secs = ring.record_rate_limit("cloud", 429, retry_after_header="25", reason="Too many requests")
        self.assertEqual(secs, 25.0)
        self.assertTrue(ring.is_cooled_down("cloud"))
        self.assertEqual(len(ring.status()), 1)

        now[0] += 26.0
        self.assertFalse(ring.is_cooled_down("cloud"))
        self.assertEqual(ring.status(), [])

        ring.record_rate_limit("hf", 402, reason="No credits")
        self.assertTrue(ring.is_cooled_down("hf"))
        ring.clear("hf")
        self.assertFalse(ring.is_cooled_down("hf"))

    def test_failover_audit_log_ring(self) -> None:
        log = FailoverAuditLog(max_events=5)
        for i in range(7):
            log.record("auto:d3", "P", f"M-{i}", degraded=(i % 2 == 0))
        items = log.list_recent(limit=10)
        self.assertEqual(len(items), 5)
        self.assertEqual(items[0]["resolved_model"], "M-6")


class TestGatewayV1MessagesAndCacheHTTP(LiveStudioServerMixin, unittest.TestCase):
    def setUp(self) -> None:
        super().setUp()
        from apps import jupiter_studio
        self.addCleanup(jupiter_studio._get_cooldown_ring().clear)

    def test_openai_v1_prompt_cache_hit_skips_second_upstream_call(self) -> None:
        from apps import jupiter_studio

        call_count = [0]

        def fake_cloud(*args, **kwargs):
            call_count[0] += 1
            return ("Deterministic response from cloud", "")

        with tempfile.TemporaryDirectory() as td:
            test_db = Path(td) / "studio_gw_cache.sqlite"
            with patch("apps.jupiter_studio._get_studio_db_path", return_value=test_db), patch.object(
                jupiter_studio.JupiterStudioHandler, "_resolve_target", return_value=("Gemma-4-31B-IT", "AMD Token Lab", False)
            ), patch.object(
                jupiter_studio.JupiterStudioHandler, "_call_cloud_direct", side_effect=fake_cloud
            ):
                payload = json.dumps({
                    "model": "auto:d3",
                    "messages": [{"role": "user", "content": "Explain EWC retention metric"}],
                    "stream": False,
                }).encode("utf-8")
                st1, _, r1 = self._raw_request("POST", "/v1/chat/completions", body=payload, headers={"Content-Type": "application/json"})
                st2, _, r2 = self._raw_request("POST", "/v1/chat/completions", body=payload, headers={"Content-Type": "application/json"})

                self.assertEqual((st1, st2), (200, 200))
                d1, d2 = json.loads(r1), json.loads(r2)
                self.assertFalse(d1["cache_hit"])
                self.assertTrue(d2["cache_hit"])
                self.assertEqual(d2["choices"][0]["message"]["content"], "Deterministic response from cloud")
                self.assertEqual(call_count[0], 1)

    def test_anthropic_v1_messages_failover_sync_stream_and_gateway_status(self) -> None:
        from apps.jupiter_studio import JupiterStudioHandler

        with tempfile.TemporaryDirectory() as td:
            test_db = Path(td) / "studio_anthropic.sqlite"
            with patch("apps.jupiter_studio._get_studio_db_path", return_value=test_db), patch.object(
                JupiterStudioHandler, "_call_cloud_direct", return_value=("", "HTTP 429 Rate limited")
            ), patch.object(
                JupiterStudioHandler, "_call_ollama_chat", return_value=("", "Ollama offline")
            ):
                st, _, raw = self._raw_request(
                    "POST",
                    "/v1/messages",
                    body=json.dumps({
                        "model": "claude-3-5-sonnet",
                        "system": "Be concise.",
                        "messages": [{"role": "user", "content": "check RTX VRAM status"}],
                        "max_tokens": 512,
                        "stream": False,
                    }).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                )
                self.assertEqual(st, 200)
                doc = json.loads(raw)
                self.assertEqual(doc["type"], "message")
                self.assertTrue(doc["degraded"])
                self.assertIn("Frank-v1", doc["model"])
                self.assertTrue(len(doc["content"][0]["text"]) > 0)

                # Streaming SSE Anthropic format
                st_s, hdrs, raw_s = self._raw_request(
                    "POST",
                    "/v1/messages",
                    body=json.dumps({
                        "model": "auto:d3",
                        "messages": [{"role": "user", "content": "quick status"}],
                        "stream": True,
                    }).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                )
                self.assertEqual(st_s, 200)
                self.assertIn("text/event-stream", hdrs.get("content-type", ""))
                sse_txt = raw_s.decode("utf-8")
                self.assertIn("event: message_start", sse_txt)
                self.assertIn("event: content_block_delta", sse_txt)
                self.assertIn("event: message_stop", sse_txt)

                st_g, _, raw_g = self._raw_request("GET", "/api/gateway/status")
                self.assertEqual(st_g, 200)
                g = json.loads(raw_g)
                self.assertIn("/v1/messages", g["endpoints"]["anthropic_v1"])
                self.assertGreaterEqual(len(g["recent_events"]), 2)

    def test_cooldown_ring_skips_cooled_provider_in_gateway_routing(self) -> None:
        import os
        from apps import jupiter_studio

        h = jupiter_studio.JupiterStudioHandler.__new__(jupiter_studio.JupiterStudioHandler)
        ring = jupiter_studio._get_cooldown_ring()
        ring.clear()
        self.addCleanup(ring.clear)

        with patch.dict(
            os.environ,
            {
                "TOKENLAB_API_KEY": "tl-real-test",
                "GROQ_API_KEY": "gsk_real_test",
                "OPENROUTER_API_KEY": "sk-or-real-test",
            },
        ):
            _, prov_before, _ = h._resolve_target("auto:d3", "Explain architecture choices", False, check_cooldown=True)
            self.assertEqual(prov_before, "AMD Token Lab")

            ring.record_rate_limit("cloud", 429, retry_after_header="30", reason="Rate limited")
            _, prov_after, _ = h._resolve_target("auto:d3", "Explain architecture choices", False, check_cooldown=True)
            self.assertNotEqual(prov_after, "AMD Token Lab")


if __name__ == "__main__":
    unittest.main()
