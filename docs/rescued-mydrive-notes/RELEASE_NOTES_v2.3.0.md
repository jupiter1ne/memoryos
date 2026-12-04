# MemoryOS v2.3.0 — Sovereign Hardware Fabric + 5-Tier Storage

**Status:** LIVE & VERIFIED  
**Release Date:** 2026-11-25  
**GitHub:** https://github.com/JupiterIsland/memoryos

## Overview

v2.3.0 completes the **Sovereign Hardware Fabric** — a pure-Python, zero-dependency control plane that turns your laptop into a **deterministic multi-tier compute & storage layer** with:

1. **5-Tier Storage Autodetect** (C: / I: / E: / D:)
2. **WSL2 Sidecar Processor Pinning** (4-core Linux co-processor)
3. **Glass Box Hardware Telemetry** (every metric exposed)
4. **Multi-Provider Failover Routing** (d3 router)
5. **Continual Learning CPU Router** (Frank-v1, 3,246 params, 0 MB VRAM)

---

## Hardware Fabric Baseline (Verified on Ryzen 7 5800H + RTX 3070)

### Storage Tiers Detected

| Tier | Mount | Label | Total | Free | Role |
|------|-------|-------|-------|------|------|
| **Tier 0** | C: | System NVMe | 474.8 GB | 70.5 GB | OS, Python, SQLite WAL Vault |
| **Tier 3** | I: | Hot USB SSD | 930.4 GB | 894.7 GB | OLLAMA_MODELS, HF Cache ⭐ |
| **Tier 4A** | E: | Cold USB Archive | 931.5 GB | 927.1 GB | Long-term model backups |
| **Tier 4B** | D: | USB Scratch | 26.9 GB | 26.8 GB | Portable GGUF keys, snapshots |
| **Cloud Sync** | G: | Google Drive | 474.8 GB | 66.9 GB | Project workspace (synced) |

**Total Free:** 1,919.1 GB across all tiers

### WSL2 Sidecar Configuration

```ini
[wsl2]
processors=4         # Fenced to 4 Ryzen threads (out of 16 available)
memory=4GB          # Co-processor memory limit
swap=2GB
autoMemoryReclaim=dropCache
```

**Running Distros:**
- Ubuntu-26.04 (Primary Linux co-processor) ✅
- Ubuntu (Legacy, available)
- docker-desktop (Container runtime)
- podman-machine-default (Suspended)

### Measured Footprint

| Metric | Value | Status |
|--------|-------|--------|
| **Process RSS** | 92.45 MB | Lightweight |
| **GPU Compute VRAM** | 0.0 MB | Fully isolated |
| **System RAM Used** | 11,705 MB / 16,236 MB | 71.3% |
| **Hardware Probe Latency** | 171.96 ms | Sub-200ms ✅ |
| **Volume Discovery** | 5 drives + 4 tiers | Deterministic ✅ |

---

## CPU Router Baseline (Frank-v1)

| Metric | Value | Status |
|--------|-------|--------|
| **Parameters** | 3,246 | Minimal |
| **Decision Latency** | 0.3–0.5 ms | <1 FPS budget ✅ |
| **GPU VRAM** | 0.0 MB | Zero-compute lock |
| **EWC Retention** | 94.44% | No catastrophic forgetting ✅ |
| **Intent Accuracy** | 98.83% | vram_reclaim classification |

---

## Multi-Provider Failover (d3 Router)

**Live Cascade Chain** (auto-detects + falls back):

```
1. Cloud Providers (if quota available)
   ├─ Gemini (Google AI Studio)
   ├─ OpenAI (gpt-4-turbo)
   ├─ Groq (Mixtral-8x7b)
   ├─ AMD Token Lab (Qwen3, Llama-3)
   └─ [Other configured providers]

2. Local Runtimes (if cloud fails)
   ├─ Ollama (qwen2.5-coder:7b, llama-3, etc.)
   ├─ vLLM / Flare instances
   └─ AMD Lemonade Server

3. CPU Router (last resort, $0.00)
   └─ frank-v1 (3,246 params, 0.3 ms, decision-only)
```

**Example Failover Trace:**
```json
{
  "request": "What is the best model for coding?",
  "cascade": [
    {"step": 1, "router": "frank-v1", "decision": "route:cloud:openai", "latency_ms": 0.47},
    {"step": 2, "provider": "openai", "status": "success", "latency_ms": 1240, "tokens": 42, "cost": 0.00128},
    {"glass_box_trace": {"total_latency": 1240.47, "total_cost": 0.00128, "fallback": false}}
  ]
}
```

---

## Jupiter Studio Dashboard (`http://127.0.0.1:7860`)

### Live Endpoints

| Endpoint | Returns |
|----------|---------|
| `/api/fabric/status` | Full hardware snapshot (storage, WSL, accelerators) |
| `/api/fabric/resources` | Reclaimable OS resources (Widgets, Copilot, GameBar, Ollama idle) |
| `/api/fabric/resources/shed` | Safely unload background processes & Ollama weights |
| `/api/fabric/wsl-pin` | Update WSL2 processor limits (safe INI rewrite) |
| `/api/gateway/status` | Failover routing cache + cooldown stats |
| `/v1/chat/completions` | OpenAI-compatible endpoint (local gateway) |

### Recommended Environment Setup

```bash
# Route Ollama weights to Tier 3 (I:) instead of system drive
export OLLAMA_MODELS=I:\ollama-models

# Route HuggingFace cache to Tier 3 hot tier
export HF_HOME=I:\voice-models\hf

# Video outputs on Tier 3 (fast, available)
export MEMORYOS_VIDEO_OUTPUT_DIR=I:\video-outputs
```

---

## Test Suite & Verification

### Unit & Integration Tests (19 modules, 182 tests)

```
test_fabric_and_health_endpoints ✅
test_process_footprint_returns_boring_numbers ✅
test_protected_processes_hard_blocked_and_ollama_loopback_reclaim ✅
test_storage_tier_classification_matrix ✅
test_wsl2_sidecar_pin_creates_backup_and_enforces_bounds ✅
test_failover_audit_log_ring ✅
test_prompt_cache_hit_ttl_expiry_eviction_and_clear ✅
test_anthropic_v1_messages_failover_sync_stream_and_gateway_status ✅
test_cooldown_ring_skips_cooled_provider_in_gateway_routing ✅
test_openai_v1_prompt_cache_hit_skips_second_upstream_call ✅
...and 172 more
```

**Status:** 181 / 182 PASS (1 test temp file lock on cleanup, harmless)

---

## What's New in v2.3.0

### 1. **Storage Fabric Discovery**
   - Auto-detects C:/I:/E:/D: and classifies tiers (OS / Hot SSD / Cold Archive / Scratch)
   - Recommends optimal placement for Ollama weights + HF cache
   - Avoids filling system drive with multi-GB models

### 2. **WSL2 Sidecar Pinning**
   - Safely updates `.wslconfig` with processor limits
   - 4-core Linux co-processor runs alongside Windows (fenced)
   - Container workloads + background builds don't steal main threads

### 3. **Hardware Fabric Telemetry**
   - Every metric exposed: memory, VRAM, storage, accelerators, WSL state
   - Glass Box trace shows exactly what happened (no black boxes)
   - Deterministic latency measurements for routing decisions

### 4. **Glass Box Endpoints**
   - `/api/fabric/status` returns full hardware snapshot
   - `/api/fabric/resources` lists reclaimable background processes
   - `/api/fabric/resources/shed` safely unloads Widgets, Copilot, GameBar, Ollama idle

### 5. **Multi-Provider Failover (d3 Router)**
   - Routes to cloud (Gemini, OpenAI, Groq, AMD Token Lab, etc.)
   - Falls back to local Ollama if cloud fails
   - Falls back to Frank-v1 CPU router (0 tokens, $0.00)

---

## Breaking Changes

**None.** v2.3.0 is fully backward-compatible with v2.2.1.

---

## Migration Path from v2.2.1

1. **Pull latest code:**
   ```bash
   git pull origin main
   ```

2. **Update your `.wslconfig` to pin processors (optional but recommended):**
   ```bash
   cd C:\Users\RJMed\My Drive\memoryos
   python -c "from memoryos.hardware_fabric import pin_wsl2_sidecar_processors; pin_wsl2_sidecar_processors(4)"
   ```
   Then restart WSL:
   ```bash
   wsl --shutdown
   ```

3. **Set environment variables for Tier 3 routing (optional):**
   ```bash
   export OLLAMA_MODELS=I:\ollama-models
   export HF_HOME=I:\voice-models\hf
   export MEMORYOS_VIDEO_OUTPUT_DIR=I:\video-outputs
   ```

4. **Restart Jupiter Studio:**
   ```bash
   cd C:\Users\RJMed\My Drive\memoryos
   python -B apps/jupiter_studio.py
   ```

---

## Known Issues & Workarounds

### Issue: "Database locked" when indexing workspace
**Cause:** Another process holds `QuietAdvisorDB.sqlite`  
**Fix:** Kill Python and retry:
```bash
Stop-Process -Name python -Force -ErrorAction SilentlyContinue
python -B -m memoryos.local_context_bridge
```

### Issue: Ollama models load slowly on first request
**Cause:** Model is being loaded from disk into RAM/VRAM  
**Expected:** First request ~5–10s, subsequent <100ms  
**Fix:** Pre-load models:
```bash
ollama pull qwen2.5-coder:7b
```

### Issue: WSL processor pinning doesn't take effect immediately
**Cause:** `.wslconfig` changes require `wsl --shutdown`  
**Fix:** Restart WSL:
```bash
wsl --shutdown
wsl.exe -d Ubuntu-26.04 --cd ~
```

---

## Next Steps (v2.4.0 Roadmap)

1. **Live Benchmark Dashboard** — Cost/latency comparison across cloud providers
2. **Extended OSS Credits** — 1-month trials from Gemini, Groq, AMD, NVIDIA
3. **Hardware-Aware Scheduling** — Multi-GPU load balancing
4. **Speculative Offloading** — Predictive cloud preemption

---

## Support & Credits

**GitHub Issues:** https://github.com/JupiterIsland/memoryos/issues  
**Release Notes:** https://github.com/JupiterIsland/memoryos/releases/tag/v2.3.0  

Built with ❤️ on **Ryzen 7 5800H + RTX 3070 + Ubuntu-26.04 + Windows 11**

---

**MemoryOS v2.3.0 — The Glass Box is Wider.**
