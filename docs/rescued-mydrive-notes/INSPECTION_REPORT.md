# Jupiter Studio Inspection Report

## Current State (Existing Server)

**Location:** `apps/jupiter_studio.py`  
**Port:** 7860 (binds to 127.0.0.1 by default)  
**Dependencies:** Pure Python stdlib (zero FastAPI/Pydantic)  
**Type:** HTTP server (BaseHTTPRequestHandler + ThreadingHTTPServer)  
**Status:** Already running all necessary endpoints

## Existing Endpoints (Verified)

### OpenAI Compatibility Layer
- ✅ `GET /v1/models` — List available models
- ✅ `POST /v1/chat/completions` — OpenAI-compatible chat endpoint (line 2815)
  - Implementation: `_handle_openai_v1_chat()` (line 5267)
  - Features: Failover cascade, cache, cooldown ring, all built-in

### Core API
- ✅ `/api/health` — System health (line 2366)
- ✅ `/api/status` — Full system status (line 2443)
- ✅ `/api/models` — List models from all providers (line 2451)
- ✅ `/api/gateway/status` — Routing status (line 2394)
- ✅ `/api/fabric/status` — Hardware fabric (line 2381)
- ✅ `/api/fabric/resources` — Resource management (line 2389)

### Router Components (Already Integrated)
- ✅ `/api/frank/status` — CPU router status (line 2491)
- ✅ `/api/frank/predict` — Intent prediction (line 2504)
- ✅ `/api/ops/ledger` — Ops ledger (line 2510)
- ✅ `/api/breakers` — Circuit breakers (line 2554)

## Decision: Don't Create Separate FastAPI Server

**Reason:** Jupiter Studio already has:
1. ✅ OpenAI-compatible `/v1` layer for Cursor/Continue/Claude
2. ✅ Failover cascade built-in (`/v1/chat/completions` already does d3 routing)
3. ✅ Zero external dependencies (pure stdlib)
4. ✅ Secure by default (127.0.0.1 binding)
5. ✅ Neural Trace integration ready

## What We Created (To Clean Up)

**Files to remove (not needed):**
- `src/memoryos/runtime/main.py` — Duplicate server
- `src/memoryos/runtime/router_api.py` — Duplicate endpoints
- `src/memoryos/runtime/router_service.py` — Can integrate into existing
- `src/memoryos/runtime/models.py` — Can use dict/dataclass instead
- `src/memoryos/providers/base.py` — Optional (keep for future)
- `src/memoryos/providers/lemonade.py` — Optional (keep for future)
- `src/memoryos/runtime/__init__.py` — Cleanup

**Keep:**
- `PLATFORM_QUICKSTART.md` — Rewrite to point to existing `/v1` endpoints
- FastAPI in requirements.txt? → Remove (not needed unless deliberate)

## Path Forward

### Option 1: Enhance Existing jupiter_studio.py (Recommended)
Add `/router/*` endpoints directly to `apps/jupiter_studio.py`:
- `/router/health` → Proxy to existing `/api/gateway/status`
- `/router/models` → Proxy to existing `/api/models`
- `/router/chat` → NEW endpoint that calls existing routing logic
- `/router/status` → Proxy to existing `/api/status`

**Changes:** 1 file (jupiter_studio.py), ~100 LOC

### Option 2: Separate FastAPI on Port 7861+ (If Needed)
If you want clean separation:
- Keep FastAPI+Pydantic as optional dependency
- Run on 7861 (not 7860)
- Binds to 127.0.0.1 only
- Document as "advanced multi-service setup"

**Changes:** Keep files, add startup script, update docs

## Recommendation

**Go with Option 1 (enhance existing):**
- Jupiter Studio is battle-tested
- Zero new dependencies
- Unified routing logic
- Secure by default
- IDE clients already work via existing `/v1` layer

The `/router/*` endpoints would be convenience wrappers around existing logic.

---

## Files Changed (Option 1 Implementation)

**Modified:**
- `apps/jupiter_studio.py` — Add ~100 LOC for `/router/*` endpoints

**Removed (Avoid Duplication):**
- Delete: `src/memoryos/runtime/main.py`
- Delete: `src/memoryos/runtime/router_api.py`
- Delete: `src/memoryos/runtime/__init__.py`

**Keep (Optional, for Future):**
- `src/memoryos/providers/base.py` — Provider abstraction (future-proof)
- `src/memoryos/providers/lemonade.py` — Lemonade integration (optional)

**Tests to Run:**
1. `python -B verify.py` — Full system check (182 tests)
2. `python -B -m unittest tests.test_gateway_cache -v` — Gateway routing
3. Manual: `curl http://127.0.0.1:7860/router/health` → Confirm endpoint exists
4. Manual: `curl http://127.0.0.1:7860/v1/chat/completions` → Confirm OpenAI compat

---

## Summary

**Stop here. Don't deploy duplicate FastAPI server on 7860.**

Jupiter Studio already does everything needed. The `/router/*` endpoints can be thin wrappers around existing logic in the same process.

Ready to add `/router/*` endpoints to `jupiter_studio.py` instead?
