"""
Sovereign Gateway Prompt Cache, 429 Cooldown Ring & Failover Ledger (v2.3.0).

Pure-Python stdlib helpers for the OpenAI (/v1/chat/completions) & Anthropic
(/v1/messages) compatibility gateways in Jupiter Studio:
1. GatewayPromptCache: thread-safe SQLite exact-match prompt cache with TTL & capacity cap
   so repeated IDE/agent sub-queries resolve at 0 tokens / sub-millisecond latency.
2. ProviderCooldownRing: parses HTTP 429 Retry-After headers (integer seconds or HTTP-date)
   and HTTP 402 credit exhaustion to cool down quota-limited providers instead of retrying blindly.
3. FailoverAuditLog: in-memory bounded ring of recent route / cache / degraded failover events.
"""

from __future__ import annotations

import email.utils
import hashlib
import json
import sqlite3
import threading
import time
from collections import deque
from contextlib import closing
from pathlib import Path
from typing import Any, Callable, Deque, Dict, List, Optional, Sequence

MAX_CACHE_ENTRIES = 1000
DEFAULT_CACHE_TTL_S = 3600.0
DEFAULT_COOLDOWN_429_S = 60.0
DEFAULT_COOLDOWN_402_S = 600.0


def parse_retry_after_seconds(raw_value: Optional[str], default_s: float = DEFAULT_COOLDOWN_429_S, max_s: float = 3600.0) -> float:
    """Parse HTTP Retry-After header (delta-seconds or RFC-7231 HTTP-date) safely."""
    clean = str(raw_value or "").strip()
    if not clean:
        return default_s
    try:
        secs = float(clean)
        if secs > 0:
            return min(max_s, secs)
        return 1.0
    except ValueError:
        pass
    try:
        dt = email.utils.parsedate_to_datetime(clean)
        delta = dt.timestamp() - time.time()
        return min(max_s, max(1.0, delta))
    except Exception:
        return default_s


class GatewayPromptCache:
    """Thread-safe SQLite exact-match prompt cache for zero-token repeat sub-queries."""

    def __init__(
        self,
        db_path: Path,
        max_entries: int = MAX_CACHE_ENTRIES,
        default_ttl_s: float = DEFAULT_CACHE_TTL_S,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.db_path = Path(db_path)
        self.max_entries = max(10, int(max_entries))
        self.default_ttl_s = max(1.0, float(default_ttl_s))
        self._clock = clock
        self._lock = threading.RLock()
        self.hits = 0
        self.misses = 0
        self.tokens_saved = 0
        self._ensure_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=5000")
        return conn

    def _ensure_schema(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock, closing(self._connect()) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS gateway_prompt_cache (
                    cache_key TEXT PRIMARY KEY,
                    model TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    response_text TEXT NOT NULL,
                    est_tokens INTEGER NOT NULL DEFAULT 0,
                    created_ts REAL NOT NULL,
                    expires_ts REAL NOT NULL,
                    hit_count INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            conn.commit()

    @staticmethod
    def build_key(
        route_model: str,
        prompt: str,
        history: Optional[Sequence[Dict[str, str]]] = None,
    ) -> str:
        canonical = json.dumps(
            {
                "m": str(route_model or "auto:d3").strip(),
                "h": list(history or []),
                "p": str(prompt or ""),
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def get(
        self,
        route_model: str,
        prompt: str,
        history: Optional[Sequence[Dict[str, str]]] = None,
    ) -> Optional[Dict[str, Any]]:
        key = self.build_key(route_model, prompt, history)
        now = self._clock()
        with self._lock, closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT cache_key, model, provider, response_text, est_tokens, expires_ts, hit_count "
                "FROM gateway_prompt_cache WHERE cache_key = ?",
                (key,),
            ).fetchone()
            if row is None:
                self.misses += 1
                return None
            if float(row["expires_ts"]) <= now:
                conn.execute("DELETE FROM gateway_prompt_cache WHERE cache_key = ?", (key,))
                conn.commit()
                self.misses += 1
                return None
            est_toks = int(row["est_tokens"] or 0)
            conn.execute(
                "UPDATE gateway_prompt_cache SET hit_count = hit_count + 1 WHERE cache_key = ?",
                (key,),
            )
            conn.commit()
            self.hits += 1
            self.tokens_saved += est_toks
            return {
                "cache_key": key,
                "model": str(row["model"]),
                "provider": str(row["provider"]),
                "content": str(row["response_text"]),
                "est_tokens": est_toks,
                "hit_count": int(row["hit_count"]) + 1,
            }

    def put(
        self,
        route_model: str,
        prompt: str,
        response_text: str,
        model_used: str,
        provider_used: str,
        history: Optional[Sequence[Dict[str, str]]] = None,
        ttl_s: Optional[float] = None,
    ) -> str:
        clean_resp = str(response_text or "")
        if not clean_resp.strip():
            return ""
        key = self.build_key(route_model, prompt, history)
        now = self._clock()
        ttl = max(1.0, float(ttl_s if ttl_s is not None else self.default_ttl_s))
        est_toks = max(1, (len(prompt) + len(clean_resp)) // 4)
        with self._lock, closing(self._connect()) as conn:
            conn.execute(
                """
                INSERT INTO gateway_prompt_cache (
                    cache_key, model, provider, response_text, est_tokens, created_ts, expires_ts, hit_count
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 0)
                ON CONFLICT(cache_key) DO UPDATE SET
                    model = excluded.model,
                    provider = excluded.provider,
                    response_text = excluded.response_text,
                    est_tokens = excluded.est_tokens,
                    created_ts = excluded.created_ts,
                    expires_ts = excluded.expires_ts
                """,
                (key, str(model_used), str(provider_used), clean_resp, est_toks, now, now + ttl),
            )
            conn.execute(
                """
                DELETE FROM gateway_prompt_cache
                WHERE cache_key NOT IN (
                    SELECT cache_key FROM gateway_prompt_cache
                    ORDER BY created_ts DESC LIMIT ?
                )
                """,
                (self.max_entries,),
            )
            conn.commit()
        return key

    def clear(self) -> int:
        with self._lock, closing(self._connect()) as conn:
            cur = conn.execute("DELETE FROM gateway_prompt_cache")
            conn.commit()
            return int(cur.rowcount or 0)

    def stats(self) -> Dict[str, Any]:
        now = self._clock()
        with self._lock, closing(self._connect()) as conn:
            conn.execute("DELETE FROM gateway_prompt_cache WHERE expires_ts <= ?", (now,))
            conn.commit()
            row = conn.execute("SELECT COUNT(*) AS cnt FROM gateway_prompt_cache").fetchone()
            stored = int(row["cnt"]) if row else 0
        return {
            "entries": stored,
            "max_entries": self.max_entries,
            "ttl_s": self.default_ttl_s,
            "hits": self.hits,
            "misses": self.misses,
            "tokens_saved": self.tokens_saved,
        }


class ProviderCooldownRing:
    """Tracks HTTP 429 Retry-After & HTTP 402 cooldown windows per cloud provider."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._lock = threading.Lock()
        self._entries: Dict[str, Dict[str, Any]] = {}

    def record_rate_limit(
        self,
        provider_key: str,
        status_code: int,
        retry_after_header: Optional[str] = None,
        reason: str = "",
    ) -> float:
        key = str(provider_key or "").strip()
        if not key:
            return 0.0
        default_s = DEFAULT_COOLDOWN_402_S if int(status_code) == 402 else DEFAULT_COOLDOWN_429_S
        cooldown_s = parse_retry_after_seconds(retry_after_header, default_s=default_s)
        now = self._clock()
        with self._lock:
            self._entries[key] = {
                "provider": key,
                "status_code": int(status_code),
                "until_mono": now + cooldown_s,
                "cooldown_s": round(cooldown_s, 1),
                "reason": str(reason or f"HTTP {status_code}")[:160],
            }
        return cooldown_s

    def is_cooled_down(self, provider_key: str) -> bool:
        key = str(provider_key or "").strip()
        now = self._clock()
        with self._lock:
            entry = self._entries.get(key)
            if not entry:
                return False
            if now >= float(entry["until_mono"]):
                self._entries.pop(key, None)
                return False
            return True

    def clear(self, provider_key: Optional[str] = None) -> None:
        with self._lock:
            if provider_key:
                self._entries.pop(str(provider_key).strip(), None)
            else:
                self._entries.clear()

    def status(self) -> List[Dict[str, Any]]:
        now = self._clock()
        active: List[Dict[str, Any]] = []
        with self._lock:
            expired = [k for k, v in self._entries.items() if now >= float(v["until_mono"])]
            for k in expired:
                self._entries.pop(k, None)
            for k, v in sorted(self._entries.items()):
                rem = max(0.0, float(v["until_mono"]) - now)
                active.append({
                    "provider": k,
                    "status_code": v["status_code"],
                    "remaining_s": round(rem, 1),
                    "reason": v["reason"],
                })
        return active


class FailoverAuditLog:
    """Bounded thread-safe log of gateway cache hits, degraded mode failovers, and cooldowns."""

    def __init__(self, max_events: int = 40) -> None:
        self._lock = threading.Lock()
        self._events: Deque[Dict[str, Any]] = deque(maxlen=max(5, int(max_events)))

    def record(
        self,
        requested_model: str,
        resolved_provider: str,
        resolved_model: str,
        degraded: bool = False,
        cache_hit: bool = False,
        failover_reason: str = "",
        latency_ms: float = 0.0,
    ) -> None:
        with self._lock:
            self._events.appendleft({
                "ts": time.strftime("%H:%M:%S", time.gmtime()),
                "requested_model": str(requested_model),
                "resolved_provider": str(resolved_provider),
                "resolved_model": str(resolved_model),
                "degraded": bool(degraded),
                "cache_hit": bool(cache_hit),
                "failover_reason": str(failover_reason or "")[:180],
                "latency_ms": round(float(latency_ms), 2),
            })

    def list_recent(self, limit: int = 20) -> List[Dict[str, Any]]:
        with self._lock:
            return list(self._events)[: max(1, int(limit))]
