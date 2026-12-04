# MemoryOS v2.3.0 — Integration Options & AMD Ecosystem

## Current State (What You Have)

✅ **AMD Token Lab** (Cloud)
- API key support in router.py
- Qwen3.8-27B, Gemma-4-31B-IT models
- d3 router gatekeeping
- Native /v1/messages endpoint

✅ **AMD Zen CPU Integration** (Local)
- amd_zen_studio.py detects Ryzen 7 5800H
- Zen3 ISA flags (AVX2, FMA, etc.)
- CPU telemetry & frame-delta math
- Ready for ZenDNN CPU inference

✅ **Ryzen AI NPU Detection** (Hardware-aware)
- XDNA / XDNA 2 NPU detection
- VitisAIExecutionProvider (ONNX Runtime)
- Fallback chain: NPU → Zen CPU → Cloud

---

## Your 4 Options Right Now

### Option 1: Wire Neural Trace into d3 Router ⭐ RECOMMENDED
**What it does:** Every routing decision gets traced to Glass Box
**Work:** 2-3 hours
**Impact:** HIGH — Unlocks Glass Box telemetry for all decisions
**Next step:** Inject TraceEvent calls at:
- frank-v1 decision point (CPU router)
- d3 provider selection (which cloud/local)
- Memory retrieval (episodic/semantic)
- Model fallback chain (Gemini → Ollama → Frank-v1)

**Result:** When you chat, sidebar shows:
```
[ROUTER] Frank-v1 → Gemini-Argon (Confidence 0.91)
[MEMORY] 3 hits from QuietAdvisorDB (Drive I:)
[OFFLOAD] SpeculativeOffloadNet: Local 0MB → Cloud GPU Active
[COST] $0.00128 (Gemini) | Latency: 1.2s
```

---

### Option 2: Build Model Forge (One-Click Deployment)
**What it does:** Click model name → auto-pulls to I: drive → auto-configures
**Work:** 3-4 hours
**Impact:** MEDIUM — Makes model management trivial
**Models to support:**
- Ollama: qwen2.5-coder:7b, llama-3, mistral
- HuggingFace: MiniCPM5-2B (NPU-ready if XDNA available)
- AMD Token Lab: Pre-configured (no pull needed)

**Result:** UI button "Add qwen2.5-coder" → system handles:
- `ollama pull qwen2.5-coder:7b`
- `export OLLAMA_MODELS=I:\ollama-models`
- Restart Ollama server
- Register in Jupiter Studio dropdown

---

### Option 3: Extend AMD Token Lab Coverage
**What it does:** Add more models + local AMD Lemonade Server support
**Work:** 1-2 hours
**Current models:** Qwen3.8-27B, Gemma-4-31B-IT
**Add:** 
- Qwen2.5-Coder (smaller, faster)
- Llama-3-70B
- Mistral-Large
- AMD's own models if available

**Local option:** AMD Lemonade Server (Ryzen AI inferencing on-box)
- 0 MB VRAM lock (like Ollama)
- AMD NPU acceleration if XDNA available
- Same /v1 gateway interface

**Result:** More routing options in d3 fallback chain

---

### Option 4: Build Chat History Organizer
**What it does:** Organize conversations by date/project/tag
**Work:** 2-3 hours
**Impact:** HIGH usability — users always find past chats
**Folders:**
- Today / Yesterday / This Week / This Month
- By Project (Jupiter Studio, Antigravity, etc.)
- Pinned (starred conversations)
- Archive (old chats, searchable)

**Backend:** Query `episodic_memory` table grouped by timestamp + project tag
**Result:** Left sidebar "Chat History" that feels like Gmail folders

---

## Recommendation (Priority Order)

1. **Wire Neural Trace into d3 Router** — 2h
   - Makes Glass Box operational immediately
   - Unblocks all other UI features
   - Proves transparency works

2. **Build Chat History Organizer** — 2.5h
   - Users see where their data lives
   - Makes sense of thousands of memories
   - Easy to test + verify

3. **Build Model Forge** — 3h
   - One-click model deployment
   - Auto-routes to I: tier
   - Removes manual `ollama pull` commands

4. **Extend AMD Token Lab** — 1h
   - Add more routing options
   - Investigate AMD Lemonade Server availability

---

## Why Option 1 First?

**Glass Box before Features.**

If you build Model Forge (Option 2) or Chat History (Option 4) without tracing, users won't see:
- Which model actually answered
- Where the memory came from
- Why a particular model was chosen
- Exact cost and latency

Option 1 is the **foundation**. Everything else plugs into it.

---

## Can These Dudes Work with AMD AI on Tolld SDK?

**Yes, but:**

1. **AMD Token Lab** (what you have): Works now. API key + https://api.tokenlab.amd.com/v1
2. **AMD Zen Studio** (amd_zen_studio.py): CPU inference, works, but limited to small models
3. **Ryzen AI + VitisAI**: Supported in amd_zen_studio.py but needs XDNA hardware + ONNX Runtime
4. **AMD Lemonade Server**: Possible but need to verify availability in your region

**The Glass Box** will route to whichever AMD component is available:
- Priority 1: AMD Token Lab (cloud, high-end models)
- Priority 2: Ryzen AI XDNA NPU (local, tiny models like MiniCPM5-2B)
- Priority 3: Zen CPU + ZenDNN (local, medium models)
- Fallback: Ollama (always available)

---

## Next Step

**Pick one:**
- **A) Wire Neural Trace into d3 Router** (Glass Box foundation)
- **B) Build Model Forge** (easy model management)
- **C) Build Chat History** (organize memories)
- **D) Extend AMD Token Lab** (more models)

What's your call?
