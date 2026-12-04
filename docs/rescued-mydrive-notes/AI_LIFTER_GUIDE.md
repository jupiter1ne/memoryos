# AI Lifter Guide — MemoryOS v2.3.0

## Overview

MemoryOS // Jupiter Studio includes a **built-in AI Lifter** (local failover gateway at `http://127.0.0.1:7860/v1`) that provides intelligent routing between cloud providers, local runtimes, and low-cost CPU routers. This guide shows you how to use it.

---

## Quick Start: Three Ways to Use Your AI Lifter

### 1. Jupiter Studio UI (Web Dashboard)

**Location:** http://127.0.0.1:7860

**How to use:**
1. Open Jupiter Studio in your browser.
2. Select a model from the dropdown:
   - `gemma4:26b` (AMD Token Lab — if quota available)
   - `qwen2.5-coder:7b` (Local Ollama — $0.00 cost)
   - `frank-v1` (CPU-only router — 3,246 params, 0 MB VRAM, <1ms decision)
3. Type your prompt and hit **Send**.
4. Watch the **Glass Box trace** show which provider handled your request, latency, and cost.

**Models Available:**
- **Cloud:** Gemini, OpenAI, Groq, AMD Token Lab
- **Local:** Ollama (qwen2.5-coder:7b, llama-3, etc.)
- **Router:** frank-v1 (cost/latency optimizer)

---

### 2. SDK / CLI Usage (Any Language)

Point your OpenAI-compatible client at the local gateway.

**Python Example:**
```python
from openai import OpenAI

client = OpenAI(
    base_url="http://127.0.0.1:7860/v1",
    api_key="local-glass-box"
)

response = client.chat.completions.create(
    model="auto:d3",  # d3 router cascades Cloud → Local Ollama → Frank-v1
    messages=[
        {"role": "user", "content": "Explain MemoryOS routing in 2 sentences."}
    ]
)

print(response.choices[0].message.content)
```

**cURL Example:**
```bash
curl -X POST http://127.0.0.1:7860/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer local-glass-box" \
  -d '{
    "model": "auto:d3",
    "messages": [{"role": "user", "content": "Hello"}]
  }'
```

**IDE Agents (Continue, Cline, Aider):**
1. Open your IDE's AI agent config (`.vscode/settings.json` or agent config file).
2. Set:
   ```json
   {
     "baseUrl": "http://127.0.0.1:7860/v1",
     "apiKey": "local-glass-box",
     "model": "auto:d3"
   }
   ```
3. All agent requests now route through your local Glass Box.

**Node.js Example:**
```javascript
const OpenAI = require('openai');

const client = new OpenAI({
  baseURL: 'http://127.0.0.1:7860/v1',
  apiKey: 'local-glass-box'
});

const message = await client.chat.completions.create({
  model: 'auto:d3',
  messages: [{ role: 'user', content: 'Hello from Node.js' }]
});

console.log(message.choices[0].message.content);
```

---

### 3. Shell / PowerShell Usage

**Zero-token git commits while quota resets** (03:59 UTC):

```powershell
# From C:\Users\RJMed\My Drive\memoryos\
powershell -ExecutionPolicy Bypass -File scripts/ship.ps1 -Message "Add AI Lifter guide"
```

This uses the local Frank-v1 router (0 tokens, <1ms) to generate commit messages.

---

## How the d3 Router Works

The `auto:d3` model selector automatically cascades through this fallback chain:

1. **Cloud Providers** (if quota available):
   - Gemini (Google)
   - OpenAI (gpt-4, gpt-4-turbo)
   - Groq (Mixtral-8x7b)
   - AMD Token Lab (Qwen3, Llama-3)

2. **Local Runtimes** (if cloud fails or provider down):
   - Ollama (qwen2.5-coder:7b, llama-3, mistral, etc.)
   - vLLM / Flare instances

3. **CPU Router** (if all else fails):
   - **frank-v1** (3,246 params, 0 MB VRAM, decision-only)
   - Cost: $0.00
   - Latency: <0.5 ms

**Example failure chain:**
- Request arrives → Frank-v1 classifies intent (0.47 ms)
- Route to OpenAI → Timeout / 500 error
- d3 detects failure → Immediate local Ollama fallback
- Qwen-coder responds in ~1–2 seconds
- Glass Box logs: `"cascade": ["cloud:openai", "cloud:failed", "local:ollama", "success"]`

---

## Switching Gmail / Google Accounts

If you have multiple Gmail accounts and want to use a different one:

### Step 1: Check Current Account

```powershell
# See which account is currently authenticated
cat .env | Select-String GEMINI_API_KEY
```

### Step 2: Switch Account (If Using Antigravity IDE Plugin)

1. Open your IDE (VSCode, Cursor, etc.)
2. Go to **Plugins Manager** or **Settings** > **Accounts**
3. Click **Sign Out** (current account)
4. Click **Sign In** and select your alternate Gmail account
5. Grant permissions when prompted

### Step 3: Get a New API Key from Google AI Studio

1. Go to **https://aistudio.google.com** (logged in as your new account)
2. Click **Get API Key** in the left sidebar
3. Create a new project or select existing one
4. Copy the generated `GEMINI_API_KEY`

### Step 4: Update .env

```powershell
# Edit .env in your repo
notepad "C:\Users\RJMed\My Drive\memoryos\.env"

# Add or update:
GEMINI_API_KEY=your-new-key-here
```

### Step 5: Restart Jupiter Studio

```powershell
# Kill existing process
Stop-Process -Name python -Force -ErrorAction SilentlyContinue

# Restart
cd "C:\Users\RJMed\My Drive\memoryos"
python -B jupiter_studio.py
```

### Important: Folder Sync / Account Issues on Windows

**Problem:** Google Drive for Desktop may lose sync if you sign out of your Windows Google account while `C:\Users\RJMed\My Drive` is active.

**Solutions:**

**Option A: Keep Current Account (Recommended for now)**
- Leave Google Drive for Desktop signed into your primary account.
- Just switch the Gemini API key in `.env` and use a different quota pool.

**Option B: Move Repo to Local Drive**
1. Clone repo to `C:\Projects\memoryos` (not on synced Google Drive):
   ```powershell
   git clone https://github.com/JupiterIsland/memoryos.git C:\Projects\memoryos
   cd C:\Projects\memoryos
   ```
2. Copy `.env` from your old location:
   ```powershell
   Copy-Item "C:\Users\RJMed\My Drive\memoryos\.env" -Destination "C:\Projects\memoryos\.env"
   ```
3. Work from the local copy. All git/data stays on your machine.

---

## Quota Management

### AMD Token Lab (richardjm2029@gmail.com)

Your quota resets daily at **03:59 UTC**.

**Current quota pool:**
- Gemma-4-31B-IT
- Qwen3.8-27B
- Llama-3-70B

**Check quota status:**
1. Log into AMD Token Lab dashboard (if available)
2. Or monitor Glass Box logs: `tail -f QuietAdvisorDB.sqlite` (shows spend + provider)

### Google Gemini (richardjm2029@gmail.com)

**Free tier:** 60 requests per minute (RPM) across all Gemini models.

**How to monitor:**
1. Go to https://aistudio.google.com/app/apimanager
2. Check **Usage** tab
3. Rate limits reset at midnight UTC

### Local / $0.00 Quota (Always Available)

```powershell
# Always works, 0 tokens, 0 latency cost:
model="frank-v1"
# or
model="ollama:qwen2.5-coder:7b"
```

---

## Glass Box Trace Example

When you send a request through Jupiter Studio, the **Glass Box** shows you exactly what happened:

```json
{
  "request_id": "req-abc123",
  "user_prompt": "Explain how Frank-v1 makes routing decisions",
  "cascade_chain": [
    {
      "step": 1,
      "router": "frank-v1",
      "latency_ms": 0.47,
      "decision": "route:cloud:gemini",
      "vram_mb": 0.0
    },
    {
      "step": 2,
      "provider": "gemini",
      "latency_ms": 1240,
      "status": "success",
      "tokens_in": 15,
      "tokens_out": 87,
      "cost_usd": 0.00042
    }
  ],
  "total_latency_ms": 1240.47,
  "total_cost_usd": 0.00042,
  "fallback_used": false,
  "audit_hash": "sha256:abc123def456..."
}
```

**Key fields:**
- `cascade_chain`: Full route taken (all hops visible)
- `fallback_used`: True if a provider failed and we switched
- `audit_hash`: Cryptographic proof of the full execution

---

## Zero-Token Workflows (For When Quota Resets)

### 1. Code Generation (Local Ollama)

```bash
# While waiting for quota reset
curl -X POST http://127.0.0.1:7860/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "ollama:qwen2.5-coder:7b",
    "messages": [{"role": "user", "content": "Generate a Python function to parse URLs"}]
  }'
```

### 2. Git Commits (frank-v1)

```powershell
powershell -ExecutionPolicy Bypass -File scripts/ship.ps1 -Message "Fix database lock in indexer"
# Generates commit message using frank-v1 (0 tokens, 0 cost)
```

### 3. Local Benchmarks (frank-v1 + Ollama)

```bash
python -B verify.py --json
# Runs all 171 tests on local hardware, includes CPU-only router latency
```

---

## Troubleshooting

### "Connection refused" at http://127.0.0.1:7860

Jupiter Studio is not running. Start it:

```powershell
cd "C:\Users\RJMed\My Drive\memoryos"
$env:PYTHONPATH = "src"
python -B jupiter_studio.py
```

Wait ~5 seconds for startup, then refresh browser.

### "Invalid API key" or 401 Unauthorized

1. Check `.env`:
   ```powershell
   cat .env | grep -E "GEMINI|OPENAI"
   ```

2. Verify key is correct at:
   - https://aistudio.google.com/app/apimanager (Gemini)
   - https://platform.openai.com/api-keys (OpenAI)

3. Restart Jupiter Studio after updating `.env`.

### High latency on first request (~5–10 seconds)

**Normal:** First request loads the embedding model (nomic-embed-text) into memory. Subsequent requests are <100ms.

### "Database locked" error when indexing

Another process has the database open. Kill it:

```powershell
Stop-Process -Name python -Force -ErrorAction SilentlyContinue
# Wait 2 seconds
Start-Sleep -Milliseconds 2000
# Retry
python -B -m memoryos.local_context_bridge
```

### Ollama model not loading

Ensure Ollama service is running:

```bash
ollama serve
# Or on Windows: ollama app (GUI)
```

Then verify model is available:

```bash
ollama pull qwen2.5-coder:7b
```

---

## Next Steps for v2.3.0

1. **Hardware Fabric Scheduling:** Multi-GPU awareness + automatic load balancing
2. **Live Benchmark Comparisons:** Cost/latency dashboard comparing cloud providers in real-time
3. **Extended OSS Credits:** Apply for 1-month trial credits from [Gemini, Groq, AMD, NVIDIA, etc.] using the template provided in `docs/OSS_GRANT_TEMPLATE.md`

---

## References

- **GitHub Release:** https://github.com/JupiterIsland/memoryos/releases/tag/v2.2.1
- **Glass Box Dashboard:** http://127.0.0.1:7860
- **API Gateway (OpenAI-compatible):** http://127.0.0.1:7860/v1
- **Benchmark Baseline:** `docs/BENCHMARK_BASELINE.md`
- **Architecture:** `ARCHITECTURE.md`

---

**Last Updated:** 2026-11-25  
**MemoryOS Version:** v2.2.1  
**Status:** Live & Verified (171 / 171 Tests PASS)
