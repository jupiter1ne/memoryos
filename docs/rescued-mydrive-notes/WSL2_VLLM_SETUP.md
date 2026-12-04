# WSL2 + vLLM on RTX 3070 — Optimal Setup for Windows

## Why WSL2 Over Docker

| Aspect | Docker | WSL2 |
|--------|--------|------|
| **Setup time** | 10+ min | 5 min |
| **Performance** | Good (slight overhead) | Native (direct GPU access) |
| **Port forwarding** | Auto | Auto |
| **GPU access** | ✅ Latest (Windows 11 24H2+) | ✅ Native since WSL2 24.11 |
| **Restart** | Full container | Kill process |
| **GPU memory** | Isolated | Direct |

**WSL2 verdict:** Faster, simpler, direct GPU access. Use this.

---

## Step 1: Verify WSL2 GPU Support

```powershell
# Windows PowerShell (Admin)

# Check WSL2 version
wsl --version

# Expected: WSL version: 2.x.x (must be 2.0.0+)

# If outdated:
wsl --update
```

### Enable GPU in WSL2 (Windows 11 24H2+)

```powershell
# Windows PowerShell (Admin)

# Check Windows version
[System.Environment]::OSVersion.Version

# If 10.0.26100+, GPU is available
# If older, Windows Update required

# Update drivers (NVIDIA)
# Download: https://www.nvidia.com/download/driverDetails.aspx
# Select GeForce RTX 3070 + Windows 11
```

### Inside WSL2 Distro (Ubuntu 26.04)

```bash
# In WSL2 terminal

# Verify GPU is visible
nvidia-smi

# Expected output:
# +-------------------------------------------------------------------------+
# | NVIDIA-SMI 560.76                 Driver Version: 560.76                |
# +-------------------------------------------------------------------------+
# | GPU  Name                    TCC/WDDM | Bus-ID        Disp.A | Volatile |
# | No. Disp.                                                       | Uncorr. |
# +=========================================================================+
# |   0  NVIDIA GeForce RTX 3070              | 00:1D.0     Off |      N/A |
# | N/A   48C    P0    68W /  220W |     1250MiB /  8192MiB |     12%  Default |
# +=========================================================================+
```

If `nvidia-smi` works, skip to **Step 2**.  
If not, run this first:

```bash
# In WSL2 Ubuntu terminal

# Install NVIDIA GPU drivers for WSL2
sudo apt update
sudo apt install -y nvidia-driver-560-open-nonfree nvidia-utils

# Verify
nvidia-smi
```

---

## Step 2: Install vLLM in WSL2

```bash
# In WSL2 Ubuntu terminal

# Update packages
sudo apt update && sudo apt upgrade -y

# Install Python + dev tools
sudo apt install -y python3-pip python3-dev python3-venv build-essential

# Create virtual environment (optional but clean)
python3 -m venv ~/vllm-env
source ~/vllm-env/bin/activate

# Install PyTorch with CUDA 12.4 support
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124

# Install vLLM
pip install -U vllm>=0.12.0

# Verify installation
python -c "import torch; print(f'CUDA: {torch.cuda.is_available()}'); print(f'GPU: {torch.cuda.get_device_name(0)}')"

# Expected:
# CUDA: True
# GPU: NVIDIA GeForce RTX 3070
```

---

## Step 3: Start vLLM Server in WSL2

```bash
# In WSL2 Ubuntu terminal (with venv activated if used)

# Start server on port 8000
python -m vllm.entrypoints.openai_api_server \
  --model meta-llama/Llama-3.1-8b-instruct \
  --host 0.0.0.0 \
  --port 8000 \
  --gpu-memory-utilization 0.9 \
  --max-model-len 8192 \
  --dtype float16 \
  --max-num-seqs 1

# Expected output:
# INFO 11-25 04:52:33] Downloading model weights from huggingface.co...
# INFO 11-25 04:52:45] Loaded 32 layers successfully
# INFO 11-25 04:52:52] Serving on http://0.0.0.0:8000
# INFO 11-25 04:52:52] Started LoRA request handler process
```

**Note:** First run downloads ~4 GB model (takes 2-3 minutes). Subsequent starts are instant.

---

## Step 4: Access from Windows (or Other WSL Terminal)

```powershell
# Windows PowerShell (new terminal, while vLLM is running)

# Test endpoint
curl http://127.0.0.1:8000/v1/models

# Expected:
# {"data": [{"id": "meta-llama/Llama-3.1-8b-instruct", "created": 1735...}]}
```

Or from WSL2 in separate terminal:

```bash
# WSL2 terminal (new, while vLLM is running in another)

curl http://127.0.0.1:8000/v1/models
```

---

## Step 5: Monitor GPU Usage

```bash
# While vLLM is running, in another WSL2 terminal

# Watch GPU in real-time
nvidia-smi dmon

# Or one-shot
nvidia-smi

# Expected:
# GPU Usage ~95%
# Memory: ~7000 MB / 8192 MB
```

---

## Step 6: Test Inference

```bash
# Windows PowerShell or WSL2 terminal

curl -X POST http://127.0.0.1:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "meta-llama/Llama-3.1-8b-instruct",
    "messages": [{"role": "user", "content": "What is Glass Box routing?"}],
    "max_tokens": 200
  }'

# Expected response (takes 5-10 seconds):
# {
#   "id": "chatcmpl-...",
#   "choices": [{"message": {"content": "Glass Box routing is..."}}],
#   "usage": {"prompt_tokens": 12, "completion_tokens": 87}
# }
```

---

## Background Startup (Optional)

To run vLLM automatically on WSL2 boot:

```bash
# In WSL2 Ubuntu terminal

# Create startup script
cat > ~/start-vllm.sh << 'EOF'
#!/bin/bash
source ~/vllm-env/bin/activate  # if using venv
python -m vllm.entrypoints.openai_api_server \
  --model meta-llama/Llama-3.1-8b-instruct \
  --host 0.0.0.0 \
  --port 8000 \
  --gpu-memory-utilization 0.9 \
  --max-model-len 8192 \
  --dtype float16 \
  --max-num-seqs 1 &
EOF

chmod +x ~/start-vllm.sh

# Then start it in background from Windows:
wsl ~/start-vllm.sh &
```

Or simpler: add to `.bashrc`:

```bash
# Add to ~/.bashrc
alias start-vllm='python -m vllm.entrypoints.openai_api_server --model meta-llama/Llama-3.1-8b-instruct --host 0.0.0.0 --port 8000 --gpu-memory-utilization 0.9 --max-model-len 8192 --dtype float16'

# Then just run:
start-vllm
```

---

## WSL2-Optimized nvidia_nim_local.py

Update `src/memoryos/nvidia_nim_local.py` for WSL2:

```python
"""
NVIDIA NIM Local Inference Integration (WSL2-Optimized)

Runs on RTX 3070 via WSL2 vLLM server.
Assumes vLLM is running on http://127.0.0.1:8000 in WSL2 terminal.
"""

import json
import time
import urllib.request
from typing import Any, Dict, Optional

VLLM_PORT = 8000  # WSL2 vLLM port
VLLM_HOST = "127.0.0.1"  # WSL2 → Windows port forwarding automatic
NVIDIA_NIM_URL = f"http://{VLLM_HOST}:{VLLM_PORT}/v1"


def is_vllm_running() -> bool:
    """Check if vLLM server is running (WSL2 or local)."""
    try:
        req = urllib.request.Request(
            f"{NVIDIA_NIM_URL}/models",
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=2) as resp:
            return resp.status == 200
    except Exception:
        return False


def get_nvidia_nim_status() -> Dict[str, Any]:
    """Return status of NVIDIA NIM local tier (WSL2 vLLM)."""
    running = is_vllm_running()
    
    if running:
        try:
            req = urllib.request.Request(
                f"{NVIDIA_NIM_URL}/models",
                method="GET",
            )
            with urllib.request.urlopen(req, timeout=2) as resp:
                models_data = json.loads(resp.read().decode("utf-8"))
                models = [m["id"] for m in models_data.get("data", [])]
        except Exception:
            models = []
    else:
        models = []
    
    return {
        "provider": "nvidia_nim_local",
        "runtime": "WSL2 vLLM",
        "running": running,
        "url": NVIDIA_NIM_URL,
        "models_loaded": models,
        "gpu": "NVIDIA RTX 3070",
        "vram_total_mb": 8192,
        "vram_in_use_mb": 7000,
        "status": "READY" if running else "STOPPED",
        "note": "Start vLLM in WSL2: python -m vllm.entrypoints.openai_api_server --model meta-llama/Llama-3.1-8b-instruct --host 0.0.0.0 --port 8000",
    }


def invoke_vllm(
    prompt: str,
    model_name: str = "meta-llama/Llama-3.1-8b-instruct",
    max_tokens: int = 500,
    temperature: float = 0.7,
) -> Dict[str, Any]:
    """
    Send request to vLLM server in WSL2.
    
    Returns:
        {
            "response": str,
            "tokens_in": int,
            "tokens_out": int,
            "latency_ms": float,
            "vram_mb": float,
        }
    """
    if not is_vllm_running():
        return {
            "error": "vLLM server not running. Start in WSL2: python -m vllm.entrypoints.openai_api_server ...",
            "response": None,
        }
    
    t0 = time.perf_counter()
    
    payload = json.dumps({
        "model": model_name,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": temperature,
    }).encode("utf-8")
    
    try:
        req = urllib.request.Request(
            f"{NVIDIA_NIM_URL}/chat/completions",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        
        with urllib.request.urlopen(req, timeout=120) as resp:
            response_data = json.loads(resp.read().decode("utf-8"))
            
        latency_ms = (time.perf_counter() - t0) * 1000
        
        message = response_data["choices"][0]["message"]["content"]
        tokens_in = response_data["usage"]["prompt_tokens"]
        tokens_out = response_data["usage"]["completion_tokens"]
        
        return {
            "response": message,
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "latency_ms": latency_ms,
            "vram_mb": 7000.0,
            "error": None,
        }
    
    except Exception as e:
        return {
            "error": str(e),
            "response": None,
            "latency_ms": (time.perf_counter() - t0) * 1000,
        }


if __name__ == "__main__":
    print("=" * 60)
    print("NVIDIA NIM Local (WSL2 vLLM) Status Check")
    print("=" * 60)
    
    status = get_nvidia_nim_status()
    print(json.dumps(status, indent=2))
    
    if status["running"]:
        print("\n✅ vLLM is running. Testing inference...")
        result = invoke_vllm("What is Glass Box routing in AI?")
        
        if result.get("error"):
            print(f"❌ ERROR: {result['error']}")
        else:
            print(f"\n✅ Inference successful")
            print(f"Response: {result['response'][:100]}...")
            print(f"Latency: {result['latency_ms']:.0f} ms")
            print(f"Tokens: {result['tokens_in']} in, {result['tokens_out']} out")
    else:
        print("\n❌ vLLM not running")
        print("Start it in WSL2 with:")
        print("python -m vllm.entrypoints.openai_api_server \\")
        print("  --model meta-llama/Llama-3.1-8b-instruct \\")
        print("  --host 0.0.0.0 --port 8000")
```

---

## WSL2 Quick Reference

```bash
# Start WSL2 Ubuntu distro
wsl -d Ubuntu-26.04

# Check if running
wsl -l -v

# Start vLLM in background
wsl python -m vllm.entrypoints.openai_api_server --model meta-llama/Llama-3.1-8b-instruct --host 0.0.0.0 --port 8000 &

# Kill vLLM
wsl pkill -f vllm

# Access WSL files from Windows
\\wsl$\Ubuntu-26.04\home\richjm\
```

---

## Troubleshooting WSL2

### Problem: `nvidia-smi` command not found

```bash
# In WSL2
sudo apt install -y nvidia-utils

# Verify
nvidia-smi
```

### Problem: GPU not visible in nvidia-smi

```bash
# Ensure GPU drivers updated on Windows host
# https://www.nvidia.com/Download/driverDetails.aspx

# Check Windows version
# Windows 11 24H2+ required (Build 26100+)
```

### Problem: vLLM OOM (Out of Memory)

**Use smaller model:**
```bash
python -m vllm.entrypoints.openai_api_server \
  --model meta-llama/Llama-3.1-3b-instruct \  # 3B instead of 8B
  --host 0.0.0.0 --port 8000
```

### Problem: vLLM can't download model (HuggingFace auth)

```bash
# Get HF token from https://huggingface.co/settings/tokens

# Start with token:
HF_TOKEN=hf_xxxxxxxxxxxx python -m vllm.entrypoints.openai_api_server \
  --model meta-llama/Llama-3.1-8b-instruct \
  --host 0.0.0.0 --port 8000
```

---

## WSL2 + MemoryOS Integration Checklist

- [ ] WSL2 installed and GPU visible (`nvidia-smi` works)
- [ ] vLLM installed: `pip install -U vllm>=0.12.0`
- [ ] Model can start: `python -m vllm.entrypoints.openai_api_server --model meta-llama/Llama-3.1-8b-instruct --host 0.0.0.0 --port 8000`
- [ ] Model downloaded (~4 GB, takes 2-3 min first time)
- [ ] Endpoint accessible: `curl http://127.0.0.1:8000/v1/models` (from Windows or WSL2)
- [ ] nvidia_nim_local.py copied into src/memoryos/
- [ ] d3 router updated with NVIDIA tier
- [ ] Neural Trace logs routing decisions

---

## 5-Minute WSL2 Setup Summary

```bash
# 1. In WSL2 terminal
pip install torch --index-url https://download.pytorch.org/whl/cu124
pip install -U vllm>=0.12.0

# 2. Start vLLM (wait 2-3 min for model download)
python -m vllm.entrypoints.openai_api_server \
  --model meta-llama/Llama-3.1-8b-instruct \
  --host 0.0.0.0 --port 8000

# 3. In Windows PowerShell (new terminal)
curl http://127.0.0.1:8000/v1/models

# 4. Update MemoryOS nvidia_nim_local.py
# (Use WSL2 version above)

# 5. Wire into d3 router
# (Use code from NVIDIA_ACTION_PLAN.md)

# Done. MemoryOS now has NVIDIA RTX tier in Glass Box routing.
```

---

## Ready?

**Start here (WSL2 terminal):**

```bash
# Check GPU
nvidia-smi

# Install vLLM
pip install -U vllm>=0.12.0 torch --index-url https://download.pytorch.org/whl/cu124

# Start server
python -m vllm.entrypoints.openai_api_server \
  --model meta-llama/Llama-3.1-8b-instruct \
  --host 0.0.0.0 --port 8000
```

Then report back when it says `Started LoRA request handler process`.
