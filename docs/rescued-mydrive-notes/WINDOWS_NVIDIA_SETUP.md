# NVIDIA NIM on Windows — RTX 3070 Setup Guide

## Windows-Specific Challenges & Solutions

| Issue | Windows | Solution |
|-------|---------|----------|
| **vLLM support** | Requires WSL2 or Docker | Use Docker Desktop (you have it) |
| **CUDA PATH** | Often unset | Docker handles it automatically |
| **GPU access** | WSL2 GPU support (new) | Docker Desktop 4.54+ with GPU |
| **Port conflicts** | Common on Windows | Use high port numbers (8001) |

---

## Option 1: Docker Desktop + NVIDIA Container (Recommended for Windows)

### Step 1: Verify Docker Desktop GPU Support

```powershell
# Check if Docker Desktop has GPU support
docker run --rm --gpus all nvidia/cuda:12.4.1-runtime-windows-ltsc2022 nvidia-smi

# Expected output:
# +-------------------------------------------------------------------------+
# | NVIDIA-SMI 555.99                 Driver Version: 555.99                |
# +-------------------------------------------------------------------------+
# | GPU  Name                    TCC/WDDM | Bus-ID        Disp.A | Volatile |
# | No. Disp.                                                       | Uncorr. |
# +=========================================================================+
# |   0  NVIDIA GeForce RTX 3070              | 00:1D.0     Off |      N/A |
# | N/A   48C    P0    68W /  220W |     1250MiB /  8192MiB |     12%  Default |
# +=========================================================================+
```

If this works, skip to **Step 2**.  
If you get `Unknown command`, install NVIDIA Container Runtime for Windows.

### Step 1.5: Install NVIDIA Container Runtime (If Needed)

```powershell
# In PowerShell (Admin)
# Option A: Via NVIDIA installers
# Download: https://developer.nvidia.com/downloads/

# Option B: Via WSL2 (easier on Windows)
wsl --update
wsl --set-default-version 2

# Then enable GPU in WSL2:
# In Docker Desktop:
# Settings → Resources → WSL Integration → Enable docker-desktop-data GPU support
```

### Step 2: Run vLLM in Docker with RTX Support

```powershell
# Windows PowerShell
# Pull vLLM image with CUDA support
docker pull vllm/vllm-openai:v0.6.3-cu124

# Run vLLM server on RTX 3070
docker run -d `
  --gpus all `
  -p 8001:8000 `
  --name vllm-server `
  vllm/vllm-openai:v0.6.3-cu124 `
  python -m vllm.entrypoints.openai_api_server `
    --model meta-llama/Llama-3.1-8b-instruct `
    --host 0.0.0.0 `
    --port 8000 `
    --gpu-memory-utilization 0.9 `
    --max-model-len 8192 `
    --dtype float16

# Check if running
docker ps

# View logs
docker logs vllm-server

# Test endpoint
curl http://127.0.0.1:8001/v1/models
```

### Step 3: Verify RTX 3070 is Being Used

```powershell
# Inside running container, check GPU usage
docker exec vllm-server nvidia-smi

# Expected:
# GPU 0: NVIDIA GeForce RTX 3070 | 7000MiB / 8192MiB (in use)
```

---

## Option 2: Native WSL2 + vLLM (Advanced, More Control)

If you want vLLM running natively in WSL2 (not Docker), follow this:

### Step 1: Enable WSL2 GPU Support

```powershell
# Windows PowerShell (Admin)

# Update WSL2
wsl --update

# Set to WSL2
wsl --set-default-version 2

# In Docker Desktop:
# Settings → Resources → WSL Integration
# ✓ Enable docker-desktop
# ✓ Enable docker-desktop-data
# ✓ Enable Ubuntu-26.04
```

### Step 2: Inside WSL2 Ubuntu Terminal

```bash
# In WSL2 Ubuntu terminal

# Update packages
sudo apt update && sudo apt upgrade -y

# Install CUDA runtime (12.4)
sudo apt install -y nvidia-driver-560-open-nonfree nvidia-utils

# Verify GPU is visible
nvidia-smi

# Install Python + vLLM
sudo apt install -y python3-pip python3-dev
pip install -U vllm>=0.12.0 torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124

# Start vLLM server
python -m vllm.entrypoints.openai_api_server \
  --model meta-llama/Llama-3.1-8b-instruct \
  --host 0.0.0.0 \
  --port 8000 \
  --gpu-memory-utilization 0.9 \
  --max-model-len 8192 \
  --dtype float16
```

### Step 3: Access from Windows

```powershell
# From Windows PowerShell, access WSL2 vLLM server
# WSL2 has automatic port forwarding to localhost

curl http://127.0.0.1:8000/v1/models
```

---

## Option 3: Local Windows (Without Docker/WSL2)

This is **hardest** but possible if you have CUDA Toolkit installed:

### Prerequisites

- NVIDIA CUDA Toolkit 12.4+ installed
- NVIDIA cuDNN installed
- Python 3.10+ with pytorch[cuda]

### Installation

```powershell
# PowerShell
pip install -U vllm torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124

# Start server
python -m vllm.entrypoints.openai_api_server `
  --model meta-llama/Llama-3.1-8b-instruct `
  --host 127.0.0.1 `
  --port 8001 `
  --gpu-memory-utilization 0.9 `
  --max-model-len 8192 `
  --dtype float16
```

---

## Recommended Path for You: **Option 1 (Docker)**

**Why:**
- ✅ Cleanest on Windows
- ✅ No CUDA toolkit installation needed
- ✅ GPU works automatically in Docker Desktop 4.54+
- ✅ Easy to stop/start
- ✅ Isolated environment

---

## Quick Start (5 Minutes)

```powershell
# 1. Verify Docker Desktop is running and GPU enabled
docker run --rm --gpus all nvidia/cuda:12.4.1-runtime-windows-ltsc2022 nvidia-smi

# 2. Run vLLM container
docker run -d `
  --gpus all `
  -p 8001:8000 `
  --name vllm-server `
  vllm/vllm-openai:v0.6.3-cu124 `
  python -m vllm.entrypoints.openai_api_server `
    --model meta-llama/Llama-3.1-8b-instruct `
    --host 0.0.0.0 `
    --port 8000 `
    --gpu-memory-utilization 0.9 `
    --max-model-len 8192 `
    --dtype float16

# 3. Wait 30 seconds for model download + initialization

# 4. Test
curl http://127.0.0.1:8001/v1/models

# 5. If working, you should see: {"data": [{"id": "meta-llama/Llama-3.1-8b-instruct", ...}]}
```

---

## Troubleshooting on Windows

### Problem: `docker: 'gpus' unknown flag`

**Cause:** Docker Desktop doesn't have GPU support enabled

**Fix:**
```powershell
# In Docker Desktop:
# Settings → Resources → General → check "Use WSL2 based engine"
# Settings → Resources → WSL Integration → check boxes for your WSL distros

# Restart Docker Desktop
```

### Problem: `CUDA out of memory` during model load

**Cause:** Llama 3.1 8B needs ~7-8 GB VRAM, RTX 3070 has 8 GB (tight)

**Fix:** Use smaller model or quantization
```powershell
# Option A: Smaller model (Llama 3.1 3B, needs ~4 GB)
docker run -d `
  --gpus all `
  -p 8001:8000 `
  --name vllm-server `
  vllm/vllm-openai:v0.6.3-cu124 `
  python -m vllm.entrypoints.openai_api_server `
    --model meta-llama/Llama-3.1-3b-instruct `
    --host 0.0.0.0 `
    --port 8000 `
    --gpu-memory-utilization 0.9

# Option B: Use quantized model (4-bit = ~2 GB)
docker run -d `
  --gpus all `
  -p 8001:8000 `
  --name vllm-server `
  vllm/vllm-openai:v0.6.3-cu124 `
  python -m vllm.entrypoints.openai_api_server `
    --model TheBloke/Mistral-7B-Instruct-v0.1-GPTQ `
    --host 0.0.0.0 `
    --port 8000 `
    --quantization gptq `
    --gpu-memory-utilization 0.9
```

### Problem: Container won't start / Model won't download

**Cause:** HuggingFace auth or network issues

**Fix:**
```powershell
# Check logs
docker logs vllm-server

# If auth error, set HF token:
docker run -d `
  --gpus all `
  -p 8001:8000 `
  -e HF_TOKEN=your_huggingface_token_here `
  --name vllm-server `
  vllm/vllm-openai:v0.6.3-cu124 `
  ...
```

---

## Windows-Specific nvidia_nim_local.py Update

Since you're on Windows with Docker, update the module:

```python
# In src/memoryos/nvidia_nim_local.py

VLLM_PORT = 8001
VLLM_HOST = "127.0.0.1"  # Docker Desktop exposes as localhost
NVIDIA_NIM_URL = f"http://{VLLM_HOST}:{VLLM_PORT}/v1"

def start_vllm_server(
    model_name: str = "meta-llama/Llama-3.1-8b-instruct",
    gpu_memory_utilization: float = 0.9,
) -> bool:
    """
    Start vLLM server via Docker on Windows.
    
    Assumes: docker pull vllm/vllm-openai:v0.6.3-cu124 already done
    """
    if is_vllm_running():
        print(f"[NIM] vLLM already running on {NVIDIA_NIM_URL}")
        return True
    
    print(f"[NIM] Starting vLLM server via Docker with {model_name}...")
    
    # Docker command for Windows PowerShell
    docker_cmd = (
        f"docker run -d --gpus all -p 8001:8000 --name vllm-server "
        f"vllm/vllm-openai:v0.6.3-cu124 "
        f"python -m vllm.entrypoints.openai_api_server "
        f"--model {model_name} --host 0.0.0.0 --port 8000 "
        f"--gpu-memory-utilization {gpu_memory_utilization} "
        f"--max-model-len 8192 --dtype float16"
    )
    
    try:
        subprocess.Popen(
            ["powershell", "-Command", docker_cmd],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        
        # Wait for server (timeout 120s for initial model download)
        for attempt in range(120):
            if is_vllm_running():
                print(f"[NIM] vLLM Docker container ready on {NVIDIA_NIM_URL}")
                return True
            time.sleep(1)
        
        print("[NIM] ERROR: vLLM failed to start within 120s")
        return False
    
    except Exception as e:
        print(f"[NIM] ERROR starting vLLM via Docker: {e}")
        return False
```

---

## Windows Verification Checklist

Before running MemoryOS with NVIDIA NIM tier:

- [ ] Docker Desktop installed and running
- [ ] GPU support enabled in Docker Desktop settings
- [ ] `docker run --rm --gpus all nvidia/cuda:... nvidia-smi` works
- [ ] vLLM image pulled: `docker pull vllm/vllm-openai:v0.6.3-cu124`
- [ ] Can start container without errors: `docker run -d --gpus all ... vllm-server`
- [ ] Can access API: `curl http://127.0.0.1:8001/v1/models`
- [ ] RTX 3070 shows in `docker exec vllm-server nvidia-smi`

---

## Windows-Specific Timeline

| Step | Time | Command |
|------|------|---------|
| **1. Test GPU in Docker** | 2 min | `docker run --rm --gpus all nvidia/cuda:... nvidia-smi` |
| **2. Pull vLLM image** | 5 min | `docker pull vllm/vllm-openai:v0.6.3-cu124` |
| **3. Start container** | 30 sec | `docker run -d --gpus all ...` |
| **4. Wait for model load** | 2-3 min | Model downloads from HuggingFace (~4 GB) |
| **5. Test endpoint** | 1 min | `curl http://127.0.0.1:8001/v1/models` |
| **6. Update nvidia_nim_local.py** | 10 min | Copy Docker-optimized version |
| **7. Wire into router** | 20 min | Add NVIDIA tier to d3 cascade |
| **8. Test routing** | 10 min | Send prompt, see Glass Box trace |

**Total Windows setup: ~15 minutes (mostly waiting for model download)**

---

## Ready to Start?

**Next command (Windows PowerShell):**

```powershell
# Test GPU in Docker
docker run --rm --gpus all nvidia/cuda:12.4.1-runtime-windows-ltsc2022 nvidia-smi
```

If this shows your RTX 3070, you're good. If not, check Docker Desktop GPU settings.

What do you see?
