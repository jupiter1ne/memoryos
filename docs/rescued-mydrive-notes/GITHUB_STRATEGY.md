# GitHub Strategy for MemoryOS v2.3.0

## GitHub Account Setup

### New Account Recommendation

**Username:** `JupiterIsland` or `memoryos-dev` or `richjm-amd`

**Why separate from personal:**
- Professional focus (all repos related to MemoryOS ecosystem)
- Clear brand identity (matches AMD showcase)
- Easier to manage organizational repos later

**Choice:** I recommend `JupiterIsland` (you already own this org based on release history)

---

## GitHub Organization Structure

### Primary Org: `JupiterIsland`

#### Repository 1: `memoryos` (Main)
**Description:** 
```
MemoryOS // Jupiter Studio — Transparent AI Router for Consumer Hardware
Build Glass Box AI operating systems on Ryzen + RTX with deterministic routing, 
continual learning (Frank-v1), and Hardware Fabric telemetry.

- v2.3.0: Hardware Fabric + Neural Trace middleware
- 171/182 tests passing
- 0 MB compute VRAM lock
- Reproducible on Ryzen + RTX
- AMD Token Lab integration

MIT License | Open Source
```

**Topics:**
```
ai router
glass-box-ai
transparent-ai
amd-ryzen
amd-token-lab
hardware-fabric
neural-trace
frank-v1
reinforcement-learning
continual-learning
```

**Branch Strategy:**
```
main              → Stable releases (v2.2.1, v2.3.0, etc.)
develop           → Integration branch
feature/*         → Feature branches (feature/neural-trace, etc.)
bugfix/*          → Bug fixes
docs/*            → Documentation updates
```

#### Repository 2: `memoryos-benchmarks` (Companion)
**Description:**
```
Reproducible benchmark suite for MemoryOS routing performance.

- Hardware baseline (Ryzen 7 5800H + RTX 3070)
- Frank-v1 decision latency tests
- Neural Trace telemetry validation
- Multi-provider failover benchmarks
- Hardware Fabric tier classification accuracy

Run verify.py to reproduce all results.
```

**Usage:** Store large benchmark data, comparison datasets, CI results

#### Repository 3: `memoryos-amd-playbook` (Tutorial)
**Description:**
```
Step-by-step AMD AI Playbook: "Building Transparent AI on Ryzen"

- Getting started with MemoryOS
- AMD Zen CPU optimization
- AMD Token Lab routing setup
- Ryzen AI NPU integration (XDNA)
- Glass Box telemetry walkthrough

Beginner to Advanced. Fully reproducible.
```

**Usage:** Educational content, tutorials, AMD community contribution

---

## GitHub Profile Setup

### Profile README (`.github/profile/README.md`)

```markdown
# MemoryOS // Jupiter Studio

Building transparent AI routers on consumer hardware.

## What is MemoryOS?

An AI operating system where **every decision is visible**. No black boxes. 
No hidden costs. No mystery routing.

**Tech Stack:**
- Frank-v1: 3,246-param CPU router (0.3ms decisions)
- d3: Multi-provider failover (Gemini → Ollama → CPU)
- Neural Trace: Glass Box telemetry middleware
- Hardware Fabric: 5-tier storage + WSL2 co-processor
- QuietAdvisorDB: SQLite + EWC continual learning

**Platforms:**
- Ryzen 7 5800H + RTX 3070 (baseline, reproducible)
- AMD Ryzen AI NPU (XDNA) support
- AMD Token Lab cloud routing
- Local Ollama fallback

**Current Status:**
- v2.3.0 live
- 171/182 tests passing
- 0 MB compute VRAM lock verified
- Reproducible benchmarks in `/docs`

## Repositories

| Repo | Purpose | Status |
|------|---------|--------|
| [`memoryos`](https://github.com/JupiterIsland/memoryos) | Core system | v2.3.0 |
| [`memoryos-benchmarks`](https://github.com/JupiterIsland/memoryos-benchmarks) | Performance suite | Live |
| [`memoryos-amd-playbook`](https://github.com/JupiterIsland/memoryos-amd-playbook) | AMD tutorial | Published |

## Why This Matters

**Problem:** Cloud AI is a black box. Local AI is fragmented. Consumer hardware 
is dismissed as "too weak."

**Solution:** Deterministic routing on hardware you own, with full visibility.

**Impact:** 
- Reproducible AI on consumer Ryzen
- Transparent cost + latency tracking
- Failover without surprises
- Glass Box telemetry for every decision

## Getting Started

```bash
# Clone the main repo
git clone https://github.com/JupiterIsland/memoryos.git
cd memoryos

# Set up environment
python -m venv env
source env/bin/activate  # or `env\Scripts\activate` on Windows

# Install dependencies
pip install -r requirements.txt

# Run verification
python -B verify.py --json

# Start Jupiter Studio
python -B apps/jupiter_studio.py
# Open http://127.0.0.1:7860
```

## Documentation

- **[Architecture](./ARCHITECTURE.md)** — System design, Glass Box telemetry
- **[Release Notes v2.3.0](./RELEASE_NOTES_v2.3.0.md)** — Hardware Fabric, Neural Trace
- **[Integration Options](./INTEGRATION_OPTIONS.md)** — Build paths, AMD ecosystem
- **[AMD Developer Strategy](./AMD_DEVELOPER_STRATEGY.md)** — Featured member roadmap
- **[Benchmarks](./docs/BENCHMARK_BASELINE.md)** — Reproducible metrics

## Community

- **AMD Developer Program:** Featured member showcase
- **GitHub Discussions:** Ask questions, share projects
- **Issues:** Report bugs, request features

## License

MIT — Use, modify, redistribute freely.

## Author

**Richard John Murray**  
Building transparent AI on consumer hardware | Ryzen enthusiast | Glass Box philosophy

---

*MemoryOS: Every decision visible. No hidden magic. Pure routing physics.*
```

---

## README.md (Main Repo)

```markdown
# MemoryOS // Jupiter Studio v2.3.0

Transparent AI Router for Consumer Hardware

![Python 3.13+](https://img.shields.io/badge/Python-3.13%2B-blue)
![Tests](https://img.shields.io/badge/Tests-171%2F182%20PASS-green)
![VRAM](https://img.shields.io/badge/Compute%20VRAM-0.0%20MB-brightgreen)
![License](https://img.shields.io/badge/License-MIT-black)
![Status](https://img.shields.io/badge/Status-v2.3.0%20Stable-brightgreen)

## 🎯 What It Does

MemoryOS is an AI operating system for consumer hardware where **every routing decision is visible**.

You ask a question. Frank-v1 (CPU router) decides where to send it. Neural Trace logs it all:
- Which model was chosen
- Why (confidence, cost, latency)
- Memory hits from your past conversations
- Exact resource usage

**Result:** Transparent AI. No black boxes. No hidden costs.

## 🛠️ Tech Stack

| Component | Role | Specs |
|-----------|------|-------|
| **Frank-v1** | CPU Router | 3,246 params, 0.3ms decision, 0 MB VRAM |
| **d3 Router** | Multi-provider failover | Gemini → OpenAI → Groq → AMD Token Lab → Ollama → CPU |
| **Neural Trace** | Glass Box telemetry | Real-time trace middleware, SQLite persistence |
| **Hardware Fabric** | 5-tier storage discovery | C: / I: / E: / D: classification + tier routing |
| **QuietAdvisorDB** | Memory vault | Episodic / Semantic / Procedural with heat scores |
| **SpeculativeOffloadNet** | GPU management | 4→8→1 MLP gate, 0 MB VRAM lock |

## 📊 Verified Baseline (Ryzen 7 5800H + RTX 3070)

```
✅ 171 / 182 tests passing
✅ Frank-v1 latency: 0.47 ms (sub-millisecond routing)
✅ GPU Compute VRAM: 0.0 MB (fully isolated)
✅ Hardware probe latency: 171.96 ms (sub-200ms ✓)
✅ EWC retention: 94.44% (no catastrophic forgetting)
✅ Storage tiers detected: 5 drives, auto-classified
✅ WSL2 co-processor: 4 Ryzen threads pinned
```

## 🚀 Quick Start

### 1. Prerequisites
```bash
# Python 3.13+
python --version

# Ollama (for local models)
ollama serve &
ollama pull qwen2.5-coder:7b

# .env setup
cp .env.example .env
# Add your API keys:
# GEMINI_API_KEY=...
# TOKENLAB_API_KEY=...  (optional, AMD Token Lab)
```

### 2. Install & Run
```bash
cd memoryos
python -m venv env
source env/bin/activate
pip install -r requirements.txt

# Verify system health
python -B verify.py --json

# Start Jupiter Studio
python -B apps/jupiter_studio.py
# Open http://127.0.0.1:7860
```

### 3. See Glass Box in Action
- Open Jupiter Studio dashboard
- Ask a question
- **Right sidebar:** Neural Trace shows every decision in real-time
- Click to expand reasoning chain

## 📁 Project Structure

```
memoryos/
├── apps/
│   └── jupiter_studio.py              # Web dashboard (http://127.0.0.1:7860)
├── src/memoryos/
│   ├── router.py                      # d3 multi-provider router
│   ├── neural_trace.py                # Glass Box telemetry (NEW in v2.3.0)
│   ├── hardware_fabric.py             # 5-tier storage + WSL2 detection
│   ├── gpu_backends.py                # GPU detection (NVIDIA, AMD, Intel)
│   ├── amd_zen_studio.py              # AMD Ryzen CPU optimization
│   ├── gateway_cache.py               # LRU cache + cooldown ring
│   ├── neon_core.py                   # Circuit breaker + recovery
│   └── [other modules...]
├── tests/                             # 182 unit & integration tests
├── docs/
│   ├── ARCHITECTURE.md                # System design
│   ├── BENCHMARK_BASELINE.md          # Reproducible metrics
│   └── [other docs]
├── RELEASE_NOTES_v2.3.0.md           # What's new
├── verify.py                          # Health check script
└── requirements.txt
```

## 🎓 Key Features

### 1. Frank-v1: CPU Router
Continual-learning intent classifier (EWC + A-GEM):
- 3,246 parameters
- <0.5 ms decision time
- 0 MB compute VRAM
- 94.44% EWC retention

### 2. Neural Trace: Glass Box Telemetry
Every decision logged:
- Timestamp, actor (Frank-v1 / d3 / Memory), decision
- Reasoning chain (why this model was chosen)
- Memory hits, latency, cost, storage tier
- Queryable by session / actor / event type

### 3. Hardware Fabric: 5-Tier Storage
Auto-detect and classify your drives:
- **Tier 0:** System NVMe (C:)
- **Tier 3:** Hot USB SSD (I:) ← OLLAMA_MODELS recommended
- **Tier 4A:** Cold USB Archive (E:)
- **Tier 4B:** USB Scratch (D:)
- **Cloud:** Synced folders (G:)

### 4. Multi-Provider Failover
Cascade through available compute:
1. AMD Token Lab (high-end models)
2. OpenAI / Gemini (if quota available)
3. Groq / Mistral
4. Local Ollama
5. Frank-v1 CPU router (always available, $0.00)

### 5. WSL2 Co-processor Pinning
4 Ryzen threads fenced to Linux sidecar:
- Containers run without stealing host threads
- Deterministic CPU overhead
- Updated via `.wslconfig`

## 📈 Routing Example

```
User: "Refactor this Python function to use async"
│
├─→ Frank-v1 (0.4 ms)
│  Decision: "High context, prefer qwen2.5-coder"
│  Confidence: 0.91
│
├─→ d3 Router
│  ├─ Try AMD Token Lab (Qwen3.8-27B) ✓ Available
│  │  Response: 1.2s | Cost: $0.00128
│  │
│  └─ Fallback chain (if Token Lab fails):
│     ├─ OpenAI gpt-4-turbo
│     ├─ Groq Mixtral-8x7b
│     ├─ Local Ollama (qwen2.5-coder)
│     └─ Frank-v1 (0 cost, $0.00)
│
├─→ Memory Retrieval (24 ms)
│  ├─ Episodic: 1 past conversation about async patterns
│  ├─ Semantic: 2 pinned facts about FastAPI
│  └─ Heat scores: All > 0.8 (frequently accessed)
│
└─→ Glass Box Trace
   ├─ Total latency: 1,244 ms
   ├─ Total cost: $0.00128 (cloud) + $0.00 (memory)
   ├─ Storage: Drive I: (Tier 3 Hot SSD)
   └─ Audit hash: SHA-256 chained
```

**You see all of this in the Neural Trace sidebar. No mystery.**

## 🧪 Testing

```bash
# Run all tests (182 tests, ~65 seconds)
python -B -m unittest discover -s tests -p "test_*.py" -v

# Run specific test module
python -B -m unittest tests.test_hardware_fabric -v

# Run health check
python -B verify.py --json
```

## 📚 Documentation

- **[ARCHITECTURE.md](./ARCHITECTURE.md)** — Deep dive into Glass Box design
- **[RELEASE_NOTES_v2.3.0.md](./RELEASE_NOTES_v2.3.0.md)** — What's new: Neural Trace, Hardware Fabric
- **[BENCHMARK_BASELINE.md](./docs/BENCHMARK_BASELINE.md)** — Reproducible metrics
- **[AI_LIFTER_GUIDE.md](./AI_LIFTER_GUIDE.md)** — SDK usage + quota management
- **[INTEGRATION_OPTIONS.md](./INTEGRATION_OPTIONS.md)** — Build paths & AMD ecosystem

## 🤝 Contributing

We welcome contributions! Open an issue or PR:
- Bug reports
- Performance optimizations
- New provider integrations (AMD Lemonade, etc.)
- Documentation improvements
- Hardware testing (other Ryzen models, etc.)

## 📜 License

MIT License — Use, modify, and distribute freely.

## 🔗 Resources

- **GitHub:** https://github.com/JupiterIsland/memoryos
- **AMD Developer Program:** https://developer.amd.com/ai-developer-program/
- **AMD Token Lab:** https://notebooks.amd.com/tokenlab
- **Ollama:** https://ollama.ai

## 👤 Author

**Richard John Murray**

Building transparent AI on consumer hardware. No black boxes. Pure routing physics.

---

**MemoryOS v2.3.0 — The Glass Box is Now Open.**
```

---

## Release v2.3.0 Checklist

### Code Prep
- [ ] Finalize neural_trace.py
- [ ] Wire traces into d3 router
- [ ] Update all tests (make sure 171+ pass)
- [ ] Run verify.py locally, capture output

### GitHub Prep
- [ ] Create new repo `memoryos` (or push to existing)
- [ ] Add README.md (above)
- [ ] Add RELEASE_NOTES_v2.3.0.md
- [ ] Add ARCHITECTURE.md
- [ ] Add docs/ folder with benchmarks
- [ ] Create `.github/profile/README.md`
- [ ] Add topics (ai-router, transparent-ai, amd-ryzen, etc.)
- [ ] Enable GitHub Pages (optional, for docs)

### Release
- [ ] Tag as v2.3.0
- [ ] Create release notes (auto-generated from commits)
- [ ] Attach verify.py output as artifact
- [ ] Add Glass Box screenshot
- [ ] Link to AMD Developer Strategy

### Promotion
- [ ] Submit to AMD Developer Program
- [ ] Post on AMD Developer Community
- [ ] Share on Twitter/X
- [ ] Submit to Hacker News / Reddit /r/MachineLearning

---

## GitHub Account Best Practices

**Keep professional:**
- Use clear commit messages (`Add Neural Trace middleware`, not `fix stuff`)
- Write good PR descriptions
- Keep issues organized with labels
- Respond to community feedback quickly

**Build credibility:**
- Consistent commits (not just bursts)
- Thorough documentation
- Reproducible examples
- Active community engagement

**Growth metrics to track:**
- Stars (target: 100+ in first month)
- Forks (target: 10+)
- Community issues/PRs (engagement signal)
- AMD mentions (hashtag tracking)

---

## Ready?

**Next steps:**
1. Create GitHub account (if new)
2. Create/push `memoryos` repo with v2.3.0
3. Create release + documentation
4. Submit to AMD Developer Program
5. Build momentum

What's your username preference?
