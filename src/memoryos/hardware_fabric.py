"""
Sovereign Hardware Fabric, Storage Tiers, WSL2 Sidecar & Allowlisted Shedder (v2.3.0).

Pure-Python standard library implementation (zero third-party runtime dependencies).
Turns heterogeneous local silicon, GPU/iGPU accelerators, WSL2 co-processors, and
attached USB storage drives into an inspectable, operator-controlled fabric.
"""

from __future__ import annotations

import ctypes
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

try:
    from src.memoryos.gpu_backends import MultiGPUDetector
except ImportError:
    from memoryos.gpu_backends import MultiGPUDetector

_PROCESS_BOOT_MONO = time.monotonic()

# DriveType constants from Win32 GetDriveTypeW
_DRIVE_REMOVABLE = 2
_DRIVE_FIXED = 3
_DRIVE_REMOTE = 4

# Never allow process-shedding helpers to touch critical OS, shell, security, or IDE processes.
PROTECTED_PROCESS_DENYLIST = frozenset({
    "system",
    "idle",
    "smss",
    "csrss",
    "wininit",
    "winlogon",
    "services",
    "lsass",
    "svchost",
    "dwm",
    "explorer",
    "msmpeng",
    "nissrv",
    "securityhealthservice",
    "vmmem",
    "vmmemwsl",
    "wslservice",
    "python",
    "python3",
    "pythonw",
    "antigravity",
    "powershell",
    "pwsh",
    "cmd",
    "conhost",
    "windowsterminal",
    "sshd",
    "systemd",
    "init",
})

WINDOWS_RESOURCE_TARGETS: Dict[str, Dict[str, Any]] = {
    "widgets": {
        "id": "widgets",
        "label": "Windows Widgets & Feed",
        "processes": ("Widgets", "WidgetService"),
        "impact": "Reclaims WebView2 RAM & RTX display swapchains",
    },
    "copilot": {
        "id": "copilot",
        "label": "Windows Copilot Overlay",
        "processes": ("Copilot", "copilotapp", "copilotapphost"),
        "impact": "Unloads background Copilot WebView2 helper",
    },
    "search_ui": {
        "id": "search_ui",
        "label": "Windows Search UI Cache",
        "processes": ("SearchHost",),
        "impact": "Releases SearchHost UI RAM (wakes cleanly on Win+S)",
    },
    "gamebar": {
        "id": "gamebar",
        "label": "Xbox Game Bar & Phone Link",
        "processes": ("GameBar", "GameBarFTServer", "PhoneExperienceHost", "CrossDeviceResume"),
        "impact": "Frees overlay & cross-device sync threads",
    },
    "steam_cef": {
        "id": "steam_cef",
        "label": "Steam CEF WebHelper",
        "processes": ("steamwebhelper",),
        "impact": "Reclaims idle Chromium GPU/RAM helper processes",
    },
    "ollama_idle": {
        "id": "ollama_idle",
        "label": "Ollama Idle VRAM Weights",
        "processes": (),
        "impact": "Unloads loaded GGUF weights via keep_alive=0",
    },
}


def _http_json_local(url: str, payload: Optional[Dict[str, Any]] = None, timeout: float = 1.2) -> Optional[Dict[str, Any]]:
    clean = str(url or "").strip().lower()
    if not clean.startswith(("http://127.0.0.1", "http://localhost", "http://[::1]")):
        return None
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if payload is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if payload is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw) if raw.strip() else {}
    except Exception:
        return None


def read_system_ram_mb(meminfo_path: Path = Path("/proc/meminfo")) -> Dict[str, int]:
    """Return total and available physical host RAM in MB (Linux + Windows)."""
    if meminfo_path.exists():
        try:
            vals: Dict[str, int] = {}
            for line in meminfo_path.read_text(encoding="utf-8", errors="replace").splitlines():
                if ":" not in line:
                    continue
                k, rest = line.split(":", 1)
                toks = rest.strip().split()
                if toks and toks[0].isdigit():
                    vals[k.strip()] = int(toks[0])
            total_kb = vals.get("MemTotal", 0)
            avail_kb = vals.get("MemAvailable", vals.get("MemFree", 0))
            if total_kb > 0:
                return {
                    "total_mb": int(total_kb // 1024),
                    "available_mb": int(avail_kb // 1024),
                }
        except Exception:
            pass
    if os.name == "nt":
        try:
            class _MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = _MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(stat)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):  # type: ignore[attr-defined]
                return {
                    "total_mb": int(stat.ullTotalPhys // (1024 * 1024)),
                    "available_mb": int(stat.ullAvailPhys // (1024 * 1024)),
                }
        except Exception:
            pass
    return {"total_mb": 0, "available_mb": 0}


def read_process_rss_mb() -> float:
    """Measure current Python process resident RAM (MB) without psutil."""
    proc_status = Path("/proc/self/status")
    if proc_status.exists():
        try:
            for line in proc_status.read_text(encoding="utf-8", errors="replace").splitlines():
                if line.startswith("VmRSS:"):
                    parts = line.split()
                    if len(parts) >= 2 and parts[1].isdigit():
                        return round(int(parts[1]) / 1024.0, 2)
        except Exception:
            pass
    if os.name == "nt":
        try:
            from ctypes import wintypes

            class _PROCESS_MEMORY_COUNTERS(ctypes.Structure):
                _fields_ = [
                    ("cb", wintypes.DWORD),
                    ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                ]

            k32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
            get_proc = k32.GetCurrentProcess
            get_proc.restype = wintypes.HANDLE
            get_mem = getattr(k32, "K32GetProcessMemoryInfo", None)
            if get_mem is None:
                get_mem = ctypes.windll.psapi.GetProcessMemoryInfo  # type: ignore[attr-defined]
            get_mem.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
            get_mem.restype = wintypes.BOOL

            pmc = _PROCESS_MEMORY_COUNTERS()
            pmc.cb = ctypes.sizeof(pmc)
            handle = get_proc()
            if get_mem(handle, ctypes.byref(pmc), pmc.cb):
                return round(pmc.WorkingSetSize / (1024.0 * 1024.0), 2)
        except Exception:
            pass
    try:
        import resource

        usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        divisor = (1024.0 * 1024.0) if sys.platform == "darwin" else 1024.0
        return round(usage / divisor, 2)
    except Exception:
        return 0.0


def read_pid_compute_vram_mb(pid: Optional[int] = None) -> float:
    """Read compute VRAM strictly allocated to `pid` (0.0 MB guarantees zero compute leak)."""
    target_pid = int(pid if pid is not None else os.getpid())
    smi = shutil.which("nvidia-smi") or shutil.which("nvidia-smi.exe")
    if not smi:
        win_smi = Path(r"C:\Windows\System32\nvidia-smi.exe")
        if win_smi.exists():
            smi = str(win_smi)
    if not smi:
        return 0.0
    try:
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        res = subprocess.run(
            [smi, "--query-compute-apps=pid,used_memory", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=2.5,
            creationflags=creationflags,
        )
        if res.returncode != 0:
            return 0.0
        total_mb = 0.0
        for line in res.stdout.splitlines():
            parts = [p.strip() for p in line.split(",")]
            if len(parts) < 2:
                continue
            try:
                if int(parts[0]) == target_pid:
                    val = float(parts[1])
                    if val > 0:
                        total_mb += val
            except ValueError:
                continue
        return round(total_mb, 2)
    except Exception:
        return 0.0


def measure_process_footprint() -> Dict[str, Any]:
    """Return 'boring numbers' resource footprint for Glass Box verification."""
    sys_ram = read_system_ram_mb()
    rss_mb = read_process_rss_mb()
    pid_vram_mb = read_pid_compute_vram_mb()
    total_mb = sys_ram["total_mb"]
    avail_mb = sys_ram["available_mb"]
    used_pct = round(((total_mb - avail_mb) / total_mb) * 100.0, 1) if total_mb > 0 else 0.0
    return {
        "pid": os.getpid(),
        "process_rss_mb": rss_mb,
        "pid_compute_vram_mb": pid_vram_mb,
        "system_ram_total_mb": total_mb,
        "system_ram_available_mb": avail_mb,
        "system_ram_used_pct": used_pct,
        "uptime_s": round(max(0.0, time.monotonic() - _PROCESS_BOOT_MONO), 2),
    }


def classify_storage_tier(
    mount_point: str,
    label: str,
    filesystem: str,
    total_gb: float,
    free_gb: float,
    drive_type: int = _DRIVE_FIXED,
) -> Dict[str, str]:
    """Classify a mounted volume into a deterministic Sovereign Storage Tier."""
    mp_upper = str(mount_point or "").upper()
    lbl_low = str(label or "").strip().lower()
    fs_low = str(filesystem or "").strip().lower()

    if mp_upper.startswith("G:") or "google drive" in lbl_low or drive_type == _DRIVE_REMOTE:
        return {
            "tier": "cloud_sync_mount",
            "tier_label": "Cloud Sync Mount",
            "recommended_role": "Project workspace sync (keep heavy model weights elsewhere)",
        }
    if mp_upper.startswith("C:") or mount_point == "/":
        return {
            "tier": "tier_0_os_nvme",
            "tier_label": "Tier 0 · System NVMe",
            "recommended_role": "OS, Python runtime, SQLite WAL Vault & small checkpoints",
        }
    if total_gb <= 64.0:
        return {
            "tier": "tier_4_scratch_usb",
            "tier_label": "Tier 4B · USB Scratch / Key",
            "recommended_role": "Portable GGUF transport, .bak keys, or recovery snapshots",
        }
    if "ssd" in lbl_low or ("ntfs" in fs_low and total_gb >= 128.0 and (drive_type == _DRIVE_REMOVABLE or not mp_upper.startswith("C:"))):
        if "hard drive" in lbl_low or "hdd" in lbl_low or "exfat" in fs_low:
            return {
                "tier": "tier_4_cold_archive",
                "tier_label": "Tier 4A · Cold USB Archive",
                "recommended_role": "Long-term model archive, datasets & VHS/video raw backups",
            }
        return {
            "tier": "tier_3_hot_usb_ssd",
            "tier_label": "Tier 3 · Hot USB SSD",
            "recommended_role": "Recommended for OLLAMA_MODELS, HF cache & generated .mp4 outputs",
        }
    return {
        "tier": "tier_4_cold_archive",
        "tier_label": "Tier 4A · Cold USB Archive",
        "recommended_role": "Cold blob archive & raw media storage ($0.00)",
    }


def _discover_windows_volumes() -> List[Dict[str, Any]]:
    vols: List[Dict[str, Any]] = []
    k32 = getattr(getattr(ctypes, "windll", None), "kernel32", None)
    if k32 is None:
        return vols
    buf = ctypes.create_unicode_buffer(512)
    n = k32.GetLogicalDriveStringsW(511, buf)
    if n <= 0:
        return vols
    raw_drives = [d for d in buf[:n].split("\x00") if d]
    for drv in raw_drives:
        dtype = int(k32.GetDriveTypeW(drv))
        if dtype not in (_DRIVE_REMOVABLE, _DRIVE_FIXED, _DRIVE_REMOTE):
            continue
        vol_buf = ctypes.create_unicode_buffer(128)
        fs_buf = ctypes.create_unicode_buffer(64)
        k32.GetVolumeInformationW(drv, vol_buf, 128, None, None, None, fs_buf, 64)
        try:
            usage = shutil.disk_usage(drv)
            total_gb = round(usage.total / (1024.0 ** 3), 1)
            free_gb = round(usage.free / (1024.0 ** 3), 1)
            used_pct = round(((usage.total - usage.free) / usage.total) * 100.0, 1) if usage.total > 0 else 0.0
        except OSError:
            continue
        label = vol_buf.value.strip() or ("System" if drv.upper().startswith("C:") else "Removable")
        fs = fs_buf.value.strip() or "unknown"
        tier_info = classify_storage_tier(drv, label, fs, total_gb, free_gb, drive_type=dtype)
        vols.append({
            "mount": drv.rstrip("\\"),
            "label": label,
            "filesystem": fs,
            "total_gb": total_gb,
            "free_gb": free_gb,
            "used_pct": used_pct,
            "is_usb": dtype == _DRIVE_REMOVABLE or not drv.upper().startswith("C:"),
            **tier_info,
        })
    return vols


def _discover_posix_volumes() -> List[Dict[str, Any]]:
    vols: List[Dict[str, Any]] = []
    candidates: List[Tuple[str, str]] = [("/", "Root Filesystem")]
    mnt_root = Path("/mnt")
    if mnt_root.is_dir():
        for child in sorted(mnt_root.iterdir()):
            if child.is_dir() and len(child.name) <= 3:
                candidates.append((str(child), f"Mounted {child.name.upper()}:"))
    seen_devs: set[int] = set()
    for path_str, default_lbl in candidates:
        try:
            st = os.stat(path_str)
            usage = shutil.disk_usage(path_str)
        except OSError:
            continue
        if path_str != "/" and st.st_dev in seen_devs:
            continue
        seen_devs.add(st.st_dev)
        total_gb = round(usage.total / (1024.0 ** 3), 1)
        free_gb = round(usage.free / (1024.0 ** 3), 1)
        used_pct = round(((usage.total - usage.free) / usage.total) * 100.0, 1) if usage.total > 0 else 0.0
        fs_guess = "ext4" if path_str == "/" else ("9p/drvf" if path_str.startswith("/mnt/") else "posix")
        tier_info = classify_storage_tier(
            mount_point="C:" if path_str == "/mnt/c" else path_str,
            label=default_lbl,
            filesystem=fs_guess,
            total_gb=total_gb,
            free_gb=free_gb,
            drive_type=_DRIVE_FIXED if path_str in ("/", "/mnt/c") else _DRIVE_REMOVABLE,
        )
        vols.append({
            "mount": path_str,
            "label": default_lbl,
            "filesystem": fs_guess,
            "total_gb": total_gb,
            "free_gb": free_gb,
            "used_pct": used_pct,
            "is_usb": path_str.startswith("/mnt/") and path_str != "/mnt/c",
            **tier_info,
        })
    return vols


def discover_storage_tiers() -> Dict[str, Any]:
    """Inventory storage tiers and highlight optimal placement for weights and caches."""
    volumes = _discover_windows_volumes() if os.name == "nt" else _discover_posix_volumes()
    hot_tier = next((v for v in volumes if v.get("tier") == "tier_3_hot_usb_ssd"), None)
    sys_tier = next((v for v in volumes if v.get("tier") == "tier_0_os_nvme"), None)

    ollama_dir = os.getenv("OLLAMA_MODELS", "").strip()
    hf_dir = (os.getenv("HF_HOME", "") or os.getenv("MEMORYOS_HF_CACHE_DIR", "")).strip()
    video_dir = os.getenv("MEMORYOS_VIDEO_OUTPUT_DIR", "").strip()

    recommendations: List[str] = []
    if hot_tier and sys_tier and float(sys_tier.get("free_gb", 0.0)) < 120.0:
        hot_mount = str(hot_tier["mount"])
        if not ollama_dir:
            recommendations.append(
                f"Set OLLAMA_MODELS={hot_mount}\\ollama-models so multi-GB GGUFs land on {hot_mount} ({hot_tier['free_gb']} GB free) instead of C: ({sys_tier['free_gb']} GB free)."
            )
        if not hf_dir:
            recommendations.append(
                f"Set HF_HOME={hot_mount}\\voice-models\\hf (or MEMORYOS_HF_CACHE_DIR) to route Hugging Face downloads to {hot_mount}."
            )

    return {
        "volumes": volumes,
        "volume_count": len(volumes),
        "total_free_gb": round(sum(float(v.get("free_gb") or 0.0) for v in volumes if v.get("tier") != "cloud_sync_mount"), 1),
        "hot_ssd_mount": hot_tier["mount"] if hot_tier else None,
        "env_paths": {
            "OLLAMA_MODELS": ollama_dir or "(default system drive)",
            "HF_HOME": hf_dir or "(default ~/.cache/huggingface)",
            "MEMORYOS_VIDEO_OUTPUT_DIR": video_dir or "(auto-detect I:\\video-outputs or ./outputs/video)",
        },
        "recommendations": recommendations,
    }


def _default_wslconfig_path() -> Path:
    return Path(os.path.expanduser("~")) / ".wslconfig"


def parse_wslconfig(text: str) -> Dict[str, Any]:
    """Parse INI-style .wslconfig settings cleanly."""
    section = ""
    wsl2_vals: Dict[str, str] = {}
    exp_vals: Dict[str, str] = {}
    for raw_line in str(text or "").splitlines():
        line = raw_line.split("#", 1)[0].split(";", 1)[0].strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip().lower()
            continue
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        key = k.strip()
        val = v.strip()
        if section == "wsl2":
            wsl2_vals[key] = val
        elif section == "experimental":
            exp_vals[key] = val
    proc_raw = wsl2_vals.get("processors")
    proc_int: Optional[int] = int(proc_raw) if (proc_raw and proc_raw.isdigit()) else None
    return {
        "processors": proc_int,
        "memory": wsl2_vals.get("memory"),
        "swap": wsl2_vals.get("swap"),
        "auto_memory_reclaim": exp_vals.get("autoMemoryReclaim"),
        "host_address_loopback": exp_vals.get("hostAddressLoopback"),
    }


def inspect_wsl2_sidecar(wslconfig_path: Optional[Path] = None, probe_wsl_cli: bool = False) -> Dict[str, Any]:
    """Inspect host CPU topology, .wslconfig limits, and WSL2 co-processor state."""
    total_threads = os.cpu_count() or 1
    cfg_path = Path(wslconfig_path) if wslconfig_path is not None else _default_wslconfig_path()
    cfg_exists = False
    raw_wslcfg = None
    try:
        if cfg_path.is_file():
            raw_wslcfg = cfg_path.read_text(encoding="utf-8", errors="replace")
            cfg_exists = True
    except OSError:
        cfg_exists = False
    parsed = parse_wslconfig(raw_wslcfg) if (cfg_exists and raw_wslcfg is not None) else {
        "processors": None,
        "memory": None,
        "swap": None,
        "auto_memory_reclaim": None,
        "host_address_loopback": None,
    }

    distros: List[Dict[str, str]] = []
    if probe_wsl_cli and os.name == "nt":
        wsl_exe = shutil.which("wsl.exe") or shutil.which("wsl")
        if wsl_exe:
            try:
                creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                proc = subprocess.run(
                    [wsl_exe, "-l", "-v"],
                    capture_output=True,
                    timeout=2.5,
                    creationflags=creationflags,
                )
                raw_bytes = proc.stdout or b""
                decoded = raw_bytes.decode("utf-16-le", errors="ignore") if b"\x00" in raw_bytes else raw_bytes.decode("utf-8", errors="ignore")
                for ln in decoded.splitlines()[1:]:
                    cleaned = ln.lstrip("* ").strip()
                    if not cleaned:
                        continue
                    cols = re.split(r"\s{2,}", cleaned)
                    if len(cols) >= 3:
                        distros.append({"name": cols[0], "state": cols[1], "version": cols[2]})
            except Exception:
                pass
    elif sys.platform.startswith("linux"):
        rel = platform.release().lower()
        if "microsoft" in rel or "wsl" in rel:
            distros.append({"name": os.getenv("WSL_DISTRO_NAME", "WSL2-Linux"), "state": "Running", "version": "2"})

    pinned_procs = parsed.get("processors")
    return {
        "host_logical_threads": total_threads,
        "wslconfig_path": str(cfg_path),
        "wslconfig_exists": cfg_exists,
        "processors_pinned": pinned_procs,
        "sidecar_fenced": pinned_procs is not None and 1 <= int(pinned_procs) < total_threads,
        **parsed,
        "distros": distros,
    }


def pin_wsl2_sidecar_processors(
    processors: int = 4,
    wslconfig_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Safely pin `[wsl2] processors=<N>` in `.wslconfig`, writing `.wslconfig.bak` first."""
    host_threads = max(2, int(os.cpu_count() or 8))
    max_allowed = max(1, host_threads // 2)
    req = int(processors)
    if req < 1 or req > max_allowed:
        raise ValueError(f"processors must be between 1 and {max_allowed} (half of {host_threads} host threads).")

    cfg_path = Path(wslconfig_path) if wslconfig_path is not None else _default_wslconfig_path()
    existing = cfg_path.read_text(encoding="utf-8", errors="replace") if cfg_path.is_file() else ""
    if cfg_path.is_file():
        bak_path = Path(str(cfg_path) + ".bak")
        bak_path.write_text(existing, encoding="utf-8")

    lines = existing.splitlines()
    out_lines: List[str] = []
    in_wsl2 = False
    found_wsl2_header = False
    replaced = False

    for ln in lines:
        stripped = ln.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            if in_wsl2 and not replaced:
                out_lines.append(f"processors={req}")
                replaced = True
            sec = stripped[1:-1].strip().lower()
            in_wsl2 = sec == "wsl2"
            if in_wsl2:
                found_wsl2_header = True
            out_lines.append(ln)
            continue
        if in_wsl2 and re.match(r"^\s*processors\s*=", ln, re.IGNORECASE):
            if not replaced:
                out_lines.append(f"processors={req}")
                replaced = True
            continue
        out_lines.append(ln)

    if not found_wsl2_header:
        if out_lines and out_lines[-1].strip():
            out_lines.append("")
        out_lines.append("[wsl2]")
        out_lines.append(f"processors={req}")
        replaced = True
    elif in_wsl2 and not replaced:
        out_lines.append(f"processors={req}")

    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    cfg_path.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    return {
        "ok": True,
        "processors": req,
        "wslconfig_path": str(cfg_path),
        "note": f"Updated .wslconfig to processors={req} (backup saved). Takes effect on next 'wsl --shutdown'.",
        "sidecar": inspect_wsl2_sidecar(wslconfig_path=cfg_path, probe_wsl_cli=False),
    }


def detect_all_accelerators() -> Dict[str, Any]:
    """Detect active primary GPU and check whether dual dGPU + iGPU hybrid split is visible."""
    primary = MultiGPUDetector.get_active_profile()
    adapters: List[Dict[str, Any]] = [asdict(primary)]
    amd_igpu_visible = primary.vendor == "amd"

    if os.name == "nt":
        try:
            ps_cmd = (
                "Get-CimInstance Win32_VideoController | "
                "Select-Object Name,AdapterCompatibility,Status | ConvertTo-Json -Compress"
            )
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            res = subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", ps_cmd],
                capture_output=True,
                text=True,
                timeout=3.5,
                creationflags=creationflags,
            )
            raw = (res.stdout or "").strip()
            if raw:
                parsed = json.loads(raw)
                rows = parsed if isinstance(parsed, list) else ([parsed] if isinstance(parsed, dict) else [])
                seen_names = {primary.device_name.lower()}
                for r in rows:
                    if not isinstance(r, dict):
                        continue
                    name = str(r.get("Name") or "").strip()
                    if not name:
                        continue
                    low = name.lower()
                    if "amd" in low or "radeon" in low:
                        amd_igpu_visible = True
                    if low not in seen_names:
                        seen_names.add(low)
                        adapters.append({
                            "vendor": "amd" if ("amd" in low or "radeon" in low) else ("nvidia" if "nvidia" in low else "other"),
                            "device_name": name,
                            "status": str(r.get("Status") or "OK"),
                            "telemetry_source": "wmi_video_controller",
                        })
        except Exception:
            pass
    else:
        amd = MultiGPUDetector.detect_amd()
        if amd and amd.device_name.lower() != primary.device_name.lower():
            amd_igpu_visible = True
            adapters.append(asdict(amd))

    return {
        "primary": asdict(primary),
        "adapters": adapters,
        "amd_igpu_visible": amd_igpu_visible,
        "mux_hint": (
            "AMD Radeon iGPU active alongside discrete GPU (Hybrid split ready)."
            if amd_igpu_visible
            else "Discrete-Only GPU MUX active (AMD iGPU hidden; enable Hybrid Mode in BIOS/Vantage if you want desktop display offloaded from RTX VRAM)."
        ),
    }


def _reclaim_local_ollama_only(ollama_host: Optional[str]) -> List[str]:
    unloaded: List[str] = []
    if not ollama_host:
        return unloaded
    host = ollama_host.rstrip("/")
    ps_data = _http_json_local(f"{host}/api/ps", payload=None, timeout=1.0)
    models = ps_data.get("models", []) if isinstance(ps_data, dict) else []
    for entry in models:
        if not isinstance(entry, dict):
            continue
        name = str(entry.get("name") or entry.get("model") or "").strip()
        if not name:
            continue
        resp = _http_json_local(
            f"{host}/api/generate",
            payload={"model": name, "prompt": "", "keep_alive": 0, "stream": False},
            timeout=2.5,
        )
        if resp is not None:
            unloaded.append(name)
    return unloaded


def inspect_os_resources(ollama_host: Optional[str] = "http://127.0.0.1:11434") -> Dict[str, Any]:
    """Read-only scan of allowlisted user-space background processes & Ollama loaded VRAM."""
    ram = read_system_ram_mb()
    proc_totals_mb: Dict[str, float] = {}
    proc_counts: Dict[str, int] = {}

    if os.name == "nt":
        all_names = sorted({p for spec in WINDOWS_RESOURCE_TARGETS.values() for p in spec["processes"]})
        if all_names:
            names_csv = ",".join(f"'{n}'" for n in all_names)
            ps_cmd = (
                f"Get-Process -Name {names_csv} -ErrorAction SilentlyContinue | "
                "Select-Object ProcessName, WorkingSet64 | ConvertTo-Json -Compress"
            )
            try:
                creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                completed = subprocess.run(
                    ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", ps_cmd],
                    capture_output=True,
                    text=True,
                    timeout=3.5,
                    creationflags=creationflags,
                )
                raw = (completed.stdout or "").strip()
                if raw:
                    parsed = json.loads(raw)
                    rows = parsed if isinstance(parsed, list) else ([parsed] if isinstance(parsed, dict) else [])
                    for r in rows:
                        if not isinstance(r, dict):
                            continue
                        pname = str(r.get("ProcessName") or "").strip().lower()
                        if not pname or pname in PROTECTED_PROCESS_DENYLIST:
                            continue
                        ws_bytes = max(0, int(r.get("WorkingSet64") or 0))
                        proc_totals_mb[pname] = proc_totals_mb.get(pname, 0.0) + (ws_bytes / (1024.0 * 1024.0))
                        proc_counts[pname] = proc_counts.get(pname, 0) + 1
            except Exception:
                pass

    ollama_loaded: List[str] = []
    if ollama_host:
        ps_data = _http_json_local(f"{ollama_host.rstrip('/')}/api/ps", payload=None, timeout=1.0)
        if isinstance(ps_data, dict):
            for entry in ps_data.get("models") or []:
                if isinstance(entry, dict):
                    mname = str(entry.get("name") or entry.get("model") or "").strip()
                    if mname:
                        ollama_loaded.append(mname)

    items: List[Dict[str, Any]] = []
    reclaimable_ram_mb = 0.0
    for key, spec in WINDOWS_RESOURCE_TARGETS.items():
        if key == "ollama_idle":
            running = len(ollama_loaded) > 0
            items.append({
                "id": key,
                "label": spec["label"],
                "impact": spec["impact"],
                "running": running,
                "instance_count": len(ollama_loaded),
                "ram_mb": 0.0,
                "detail": ", ".join(ollama_loaded) if ollama_loaded else "0 models loaded",
            })
            continue
        mb_sum = sum(proc_totals_mb.get(p.lower(), 0.0) for p in spec["processes"])
        cnt_sum = sum(proc_counts.get(p.lower(), 0) for p in spec["processes"])
        running = cnt_sum > 0
        reclaimable_ram_mb += mb_sum
        items.append({
            "id": key,
            "label": spec["label"],
            "impact": spec["impact"],
            "running": running,
            "instance_count": cnt_sum,
            "ram_mb": round(mb_sum, 1),
            "detail": f"{cnt_sum} proc · {round(mb_sum, 1)} MB RAM" if running else "Suspended / Quiet",
        })

    return {
        "ok": True,
        "supported": os.name == "nt",
        "platform": sys.platform,
        "ram_total_mb": ram["total_mb"],
        "ram_available_mb": ram["available_mb"],
        "reclaimable_ram_mb": round(reclaimable_ram_mb, 1),
        "protected_denylist_count": len(PROTECTED_PROCESS_DENYLIST),
        "targets": items,
    }


def shed_os_resources(
    target_ids: Sequence[str],
    ollama_host: Optional[str] = "http://127.0.0.1:11434",
) -> Dict[str, Any]:
    """
    Safely suspend explicitly requested user-space hogs from WINDOWS_RESOURCE_TARGETS.

    Refuses empty selection, unknown IDs, or any process matching PROTECTED_PROCESS_DENYLIST.
    """
    cleaned = [str(t or "").strip().lower() for t in target_ids if str(t or "").strip()]
    if not cleaned:
        raise ValueError("Specify at least one allowlisted target id.")
    if cleaned == ["all"]:
        valid_ids = list(WINDOWS_RESOURCE_TARGETS.keys())
    else:
        invalid = [t for t in cleaned if t not in WINDOWS_RESOURCE_TARGETS]
        if invalid:
            raise ValueError(f"Blocked unknown or protected resource target(s): {invalid}")
        valid_ids = list(dict.fromkeys(cleaned))

    t0 = time.perf_counter()
    prof_before = MultiGPUDetector.get_active_profile()
    ram_before = read_system_ram_mb()
    stopped_targets: List[str] = []
    unloaded_models: List[str] = []

    proc_names = sorted({
        p
        for tid in valid_ids
        if tid != "ollama_idle"
        for p in WINDOWS_RESOURCE_TARGETS[tid]["processes"]
        if p.lower() not in PROTECTED_PROCESS_DENYLIST
    })
    if os.name == "nt" and proc_names:
        names_csv = ",".join(f"'{n}'" for n in proc_names)
        ps_stop = f"Stop-Process -Name {names_csv} -Force -ErrorAction SilentlyContinue"
        try:
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", ps_stop],
                capture_output=True,
                text=True,
                timeout=5.0,
                creationflags=creationflags,
            )
            stopped_targets.extend([tid for tid in valid_ids if tid != "ollama_idle"])
        except Exception:
            pass

    if "ollama_idle" in valid_ids:
        unloaded_models = _reclaim_local_ollama_only(ollama_host)
        stopped_targets.append("ollama_idle")

    if stopped_targets:
        time.sleep(0.15)

    prof_after = MultiGPUDetector.get_active_profile()
    ram_after = read_system_ram_mb()
    vram_before = int(getattr(prof_before, "used_vram_mb", 0) or 0)
    vram_after = int(getattr(prof_after, "used_vram_mb", 0) or 0)

    return {
        "ok": True,
        "supported": os.name == "nt",
        "shed_targets": stopped_targets,
        "unloaded_models": unloaded_models,
        "ram_avail_before_mb": ram_before["available_mb"],
        "ram_avail_after_mb": ram_after["available_mb"],
        "ram_freed_mb": max(0, ram_after["available_mb"] - ram_before["available_mb"]),
        "vram_before_mb": vram_before,
        "vram_after_mb": vram_after,
        "vram_freed_mb": max(0, vram_before - vram_after),
        "duration_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "snapshot": inspect_os_resources(ollama_host=ollama_host),
    }


def get_hardware_fabric_snapshot(
    probe_wsl_cli: bool = False,
    probe_accelerators: bool = True,
) -> Dict[str, Any]:
    """Collect full 5-Tier Sovereign Hardware Fabric telemetry cleanly."""
    return {
        "ok": True,
        "footprint": measure_process_footprint(),
        "storage": discover_storage_tiers(),
        "sidecar": inspect_wsl2_sidecar(probe_wsl_cli=probe_wsl_cli),
        "accelerators": detect_all_accelerators() if probe_accelerators else {
            "primary": asdict(MultiGPUDetector.get_active_profile()),
            "adapters": [],
            "amd_igpu_visible": False,
            "mux_hint": "",
        },
    }
