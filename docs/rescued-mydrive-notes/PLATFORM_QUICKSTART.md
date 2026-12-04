# Jupiter Platform v2.4.0 — Quick Start

## Installation

```bash
cd memoryos
pip install -r requirements.txt
```

## Configuration

Set your Lemonade API key:

```bash
export LEMONADE_API_KEY=your_key_here
export LEMONADE_BASE_URL=https://api.lemonade.amd.com/v1
```

## Start Server

```bash
# From memoryos root
export PYTHONPATH=src
python -B src/memoryos/runtime/main.py
```

Expected output:
```
╔════════════════════════════════════════════════════════════╗
║          JUPITER PLATFORM v2.4.0                           ║
║          Starting on http://127.0.0.1:7860                 ║
╚════════════════════════════════════════════════════════════╝

Uvicorn running on http://127.0.0.1:7860
Press CTRL+C to quit
```

## Test Endpoints

### Health Check
```bash
curl http://127.0.0.1:7860/router/health
```

**Response:**
```json
{
  "status": "healthy",
  "providers_online": 1,
  "total_providers": 1
}
```

### List Models
```bash
curl http://127.0.0.1:7860/router/models
```

**Response:**
```json
{
  "models": [
    {
      "id": "qwen3.8-27b",
      "name": "Qwen 3.8 27B",
      "provider": "lemonade",
      "context_window": 32768,
      "cost_per_1k_tokens": 0.012
    }
  ],
  "total": 1
}
```

### Chat (Router)
```bash
curl -X POST http://127.0.0.1:7860/router/chat \
  -H "Content-Type: application/json" \
  -d '{
    "model": "qwen3.8-27b",
    "message": "What is Glass Box routing?",
    "max_tokens": 200
  }'
```

**Response:**
```json
{
  "provider": "lemonade",
  "model": "qwen3.8-27b",
  "response": "Glass Box routing is...",
  "tokens_in": 12,
  "tokens_out": 87,
  "latency_ms": 1240.5,
  "cost_usd": 0.00118,
  "fallback_used": false
}
```

### OpenAI-Compatible Endpoint
```bash
curl -X POST http://127.0.0.1:7860/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "qwen3.8-27b",
    "messages": [{"role": "user", "content": "Hello"}]
  }'
```

**Response:**
```json
{
  "id": "chatcmpl-jupiter-001",
  "object": "chat.completion",
  "choices": [
    {
      "message": {"role": "assistant", "content": "..."},
      "finish_reason": "stop"
    }
  ],
  "usage": {"prompt_tokens": 1, "completion_tokens": 10}
}
```

### Teletext
```bash
curl http://127.0.0.1:7860/teletext
```

## Connect IDEs

### Cursor
```
Settings → AI Provider → Custom OpenAI-compatible
API Endpoint: http://127.0.0.1:7860/v1
API Key: (leave empty or any value)
```

### Continue
```
Add to .vscode/settings.json:
{
  "continue.autoCompleteModel": {
    "provider": "openai",
    "model": "qwen3.8-27b",
    "apiBase": "http://127.0.0.1:7860/v1"
  }
}
```

### Claude Desktop / Cline
```
Settings → LLM Providers → Custom
Base URL: http://127.0.0.1:7860/v1
Model: qwen3.8-27b
API Key: (optional)
```

## Architecture

```
Client (Cursor/Continue/etc)
  ↓
FastAPI
  ├─ /router/health      → Provider status
  ├─ /router/models      → Model list
  ├─ /router/chat        → Jupiter routing
  ├─ /v1/chat/completions → OpenAI-compatible
  └─ /teletext           → Welcome screen
  ↓
RouterService
  ├─ Frank-v1            → Intent classification (0.3ms)
  ├─ d3 Router           → Provider selection
  └─ Fallback chain      → Cascade through providers
  ↓
Providers
  ├─ Lemonade            → AMD Token Lab
  ├─ Ollama              → Local inference
  └─ DeepSeek            → Cloud fallback
  ↓
Neural Trace
  └─ Glass Box telemetry → Every decision logged
```

## Glass Box Tracing

Every routing decision is logged to `QuietAdvisorDB.sqlite` with:
- Provider selected
- Reasoning (why)
- Latency + cost
- Tokens in/out
- Audit hash

Query traces:
```bash
python -c "
from memoryos.neural_trace import get_tracer
tracer = get_tracer()
for trace in tracer.get_session_traces(limit=10):
    print(f'{trace.actor} → {trace.decision}')
"
```

## Troubleshooting

### "LEMONADE_API_KEY not configured"
```bash
export LEMONADE_API_KEY=your_key
python -B src/memoryos/runtime/main.py
```

### "No models available"
Check provider status:
```bash
curl http://127.0.0.1:7860/router/status
```

### Port 7860 already in use
```bash
export JUPITER_PORT=7861
python -B src/memoryos/runtime/main.py
```

---

**Jupiter is now a platform, not a script.**

Go from here to multi-node deployment, Kubernetes, or just rock the local routing.
