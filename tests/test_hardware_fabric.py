"""Unit & live HTTP tests for Hardware Fabric, Storage Tiers, WSL2 fence & Safe Shedder (v2.3.0)."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.memoryos import hardware_fabric
from tests.test_jupiter_studio import LiveStudioServerMixin


class TestHardwareFabricUnit(unittest.TestCase):
    def test_storage_tier_classification_matrix(self) -> None:
        c_tier = hardware_fabric.classify_storage_tier("C:\\", "System", "NTFS", 474.8, 74.4, drive_type=3)
        i_tier = hardware_fabric.classify_storage_tier("I:\\", "SSD", "NTFS", 930.4, 894.7, drive_type=2)
        e_tier = hardware_fabric.classify_storage_tier("E:\\", "Hard Drive", "exFAT", 931.5, 927.1, drive_type=2)
        d_tier = hardware_fabric.classify_storage_tier("D:\\", "New Volume", "NTFS", 26.9, 26.8, drive_type=2)
        g_tier = hardware_fabric.classify_storage_tier("G:\\", "Google Drive", "FAT32", 474.8, 70.7, drive_type=3)

        self.assertEqual(c_tier["tier"], "tier_0_os_nvme")
        self.assertEqual(i_tier["tier"], "tier_3_hot_usb_ssd")
        self.assertEqual(e_tier["tier"], "tier_4_cold_archive")
        self.assertEqual(d_tier["tier"], "tier_4_scratch_usb")
        self.assertEqual(g_tier["tier"], "cloud_sync_mount")

        fake_vols = [
            {"mount": "C:", "label": "OS", "filesystem": "NTFS", "total_gb": 474.8, "free_gb": 74.4, "tier": "tier_0_os_nvme", "tier_label": "Tier 0", "recommended_role": "OS"},
            {"mount": "I:", "label": "SSD", "filesystem": "NTFS", "total_gb": 930.4, "free_gb": 894.7, "tier": "tier_3_hot_usb_ssd", "tier_label": "Tier 3", "recommended_role": "Hot SSD"},
        ]
        with patch.object(hardware_fabric, "_discover_windows_volumes", return_value=fake_vols), patch.object(
            hardware_fabric, "_discover_posix_volumes", return_value=fake_vols
        ), patch.dict(os.environ, {"OLLAMA_MODELS": "", "HF_HOME": "", "MEMORYOS_HF_CACHE_DIR": ""}):
            rep = hardware_fabric.discover_storage_tiers()
        self.assertEqual(rep["hot_ssd_mount"], "I:")
        self.assertTrue(any("OLLAMA_MODELS=I:" in r for r in rep["recommendations"]))

    def test_wsl2_sidecar_pin_creates_backup_and_enforces_bounds(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cfg = Path(td) / ".wslconfig"
            cfg.write_text(
                "[experimental]\nhostAddressLoopback=true\n\n[wsl2]\nmemory=4GB\nswap=2GB\n",
                encoding="utf-8",
            )
            with patch("os.cpu_count", return_value=16):
                res = hardware_fabric.pin_wsl2_sidecar_processors(processors=4, wslconfig_path=cfg)
                self.assertTrue(res["ok"])
                self.assertEqual(res["processors"], 4)
                self.assertEqual(res["sidecar"]["processors_pinned"], 4)
                self.assertTrue(res["sidecar"]["sidecar_fenced"])
                bak = Path(td) / ".wslconfig.bak"
                self.assertTrue(bak.is_file())
                self.assertNotIn("processors=4", bak.read_text(encoding="utf-8"))

                # Update existing value idempotently without duplicating lines
                res2 = hardware_fabric.pin_wsl2_sidecar_processors(processors=6, wslconfig_path=cfg)
                self.assertEqual(res2["sidecar"]["processors_pinned"], 6)
                txt = cfg.read_text(encoding="utf-8")
                self.assertEqual(txt.count("processors="), 1)
                self.assertIn("memory=4GB", txt)
                self.assertIn("hostAddressLoopback=true", txt)

                # Reject out-of-bounds values that could starve the host OS
                for bad in (0, -2, 9, 16):
                    with self.assertRaises(ValueError):
                        hardware_fabric.pin_wsl2_sidecar_processors(processors=bad, wslconfig_path=cfg)

    def test_protected_processes_hard_blocked_and_ollama_loopback_reclaim(self) -> None:
        for bad in ("explorer", "svchost", "lsass", "csrss", "python", "antigravity", "msmpeng", "system", "unknown_bin"):
            with self.assertRaises(ValueError):
                hardware_fabric.shed_os_resources([bad])
        with self.assertRaises(ValueError):
            hardware_fabric.shed_os_resources([])

        calls = []

        def fake_local(url, payload=None, timeout=1.2):
            calls.append((url, payload))
            if url.endswith("/api/ps"):
                return {"models": [{"name": "qwen2.5-coder:7b"}]}
            if url.endswith("/api/generate"):
                return {"done": True}
            return {}

        prof = SimpleNamespace(used_vram_mb=2048, total_vram_mb=8192)
        with patch.object(hardware_fabric, "_http_json_local", side_effect=fake_local), patch.object(
            hardware_fabric.MultiGPUDetector, "get_active_profile", return_value=prof
        ), patch.object(hardware_fabric, "read_system_ram_mb", return_value={"total_mb": 16384, "available_mb": 6400}):
            res = hardware_fabric.shed_os_resources(["ollama_idle"], ollama_host="http://127.0.0.1:11434")

        self.assertTrue(res["ok"])
        self.assertEqual(res["shed_targets"], ["ollama_idle"])
        self.assertEqual(res["unloaded_models"], ["qwen2.5-coder:7b"])
        self.assertIsNone(hardware_fabric._http_json_local("https://evil.example/api/ps"))

    def test_process_footprint_returns_boring_numbers(self) -> None:
        with patch.object(hardware_fabric, "read_pid_compute_vram_mb", return_value=0.0):
            fp = hardware_fabric.measure_process_footprint()
        self.assertGreater(fp["pid"], 0)
        self.assertGreaterEqual(fp["process_rss_mb"], 0.0)
        self.assertEqual(fp["pid_compute_vram_mb"], 0.0)


class TestHardwareFabricHTTP(LiveStudioServerMixin, unittest.TestCase):
    def test_fabric_and_health_endpoints(self) -> None:
        st, _, raw = self._raw_request("GET", "/api/health")
        self.assertEqual(st, 200)
        h = json.loads(raw)
        self.assertEqual(h["status"], "ok")
        self.assertIn("footprint", h)

        with patch("src.memoryos.hardware_fabric.detect_all_accelerators", return_value={
            "primary": {"vendor": "nvidia", "device_name": "RTX 3070 Laptop GPU"},
            "adapters": [],
            "amd_igpu_visible": False,
            "mux_hint": "Discrete MUX active",
        }):
            st, _, raw = self._raw_request("GET", "/api/fabric/status?probe_acc=1&probe_wsl=0")
        self.assertEqual(st, 200)
        fab = json.loads(raw)
        self.assertIn("footprint", fab)
        self.assertIn("storage", fab)
        self.assertIn("sidecar", fab)

        st, _, raw = self._raw_request("GET", "/api/fabric/resources")
        self.assertEqual(st, 200)
        res = json.loads(raw)
        self.assertGreaterEqual(res["protected_denylist_count"], 20)

        # Reject invalid target via HTTP cleanly (400)
        st, _, _ = self._raw_request(
            "POST",
            "/api/fabric/resources/shed",
            body=json.dumps({"targets": ["explorer"]}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(st, 400)

        # Pinning WSL2 uses patched temporary .wslconfig safely
        with tempfile.TemporaryDirectory() as td:
            cfg = Path(td) / ".wslconfig"
            cfg.write_text("[wsl2]\nmemory=4GB\n", encoding="utf-8")
            with patch("src.memoryos.hardware_fabric._default_wslconfig_path", return_value=cfg), patch(
                "os.cpu_count", return_value=16
            ):
                st, _, raw = self._raw_request(
                    "POST",
                    "/api/fabric/wsl-pin",
                    body=json.dumps({"processors": 4}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                )
            self.assertEqual(st, 200)
            self.assertIn("processors=4", cfg.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
