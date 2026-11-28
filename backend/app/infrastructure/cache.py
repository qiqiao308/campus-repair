"""缓存层：优先 Redis，不可用时自动降级为进程内缓存。

业务数据始终以 MySQL 为准，缓存只用于加速与短期状态，
因此 Redis 故障不影响主流程（开发环境未装 Redis 也能跑通）。
"""
from __future__ import annotations

import json
import logging
import threading
import time
from typing import Any

import redis
from redis.exceptions import RedisError

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class Cache:
    def __init__(self) -> None:
        settings = get_settings()
        self._url = settings.redis_url
        self._client: redis.Redis | None = None
        self._disabled_until = 0.0
        self._memory: dict[str, tuple[float, str]] = {}
        self._lock = threading.Lock()
        self.using_redis = False

    # ---------- 连接 ----------
    def _get_client(self) -> redis.Redis | None:
        if time.time() < self._disabled_until:
            return None
        if self._client is None:
            self._client = redis.Redis.from_url(
                self._url,
                decode_responses=True,
                socket_connect_timeout=1,
                socket_timeout=1,
                retry_on_timeout=False,
            )
        return self._client

    def _degrade(self, exc: Exception) -> None:
        if self.using_redis:
            logger.warning("Redis 不可用，降级为进程内缓存: %s", exc)
        self.using_redis = False
        self._disabled_until = time.time() + 30

    def ping(self) -> bool:
        client = self._get_client()
        if client is None:
            return False
        try:
            client.ping()
            self.using_redis = True
            return True
        except RedisError as exc:
            self._degrade(exc)
            return False

    # ---------- 基础操作 ----------
    def get_json(self, key: str) -> Any | None:
        client = self._get_client()
        if client is not None:
            try:
                raw = client.get(key)
                self.using_redis = True
                return json.loads(raw) if raw else None
            except (RedisError, ValueError) as exc:
                self._degrade(exc)
        with self._lock:
            item = self._memory.get(key)
            if not item:
                return None
            expires_at, raw = item
            if expires_at < time.time():
                self._memory.pop(key, None)
                return None
            return json.loads(raw)

    def set_json(self, key: str, value: Any, ttl: int) -> None:
        raw = json.dumps(value, ensure_ascii=False, default=str)
        client = self._get_client()
        if client is not None:
            try:
                client.setex(key, ttl, raw)
                self.using_redis = True
                return
            except RedisError as exc:
                self._degrade(exc)
        with self._lock:
            self._memory[key] = (time.time() + ttl, raw)

    def delete(self, *keys: str) -> None:
        client = self._get_client()
        if client is not None and keys:
            try:
                client.delete(*keys)
            except RedisError as exc:
                self._degrade(exc)
        with self._lock:
            for key in keys:
                self._memory.pop(key, None)

    def incr_with_ttl(self, key: str, ttl: int) -> int:
        """计数窗口：用于登录失败次数、限流等。"""
        client = self._get_client()
        if client is not None:
            try:
                value = client.incr(key)
                if value == 1:
                    client.expire(key, ttl)
                self.using_redis = True
                return int(value)
            except RedisError as exc:
                self._degrade(exc)
        now = time.time()
        with self._lock:
            expires_at, raw = self._memory.get(key, (now + ttl, "0"))
            if expires_at < now:
                expires_at, raw = now + ttl, "0"
            value = int(raw) + 1
            self._memory[key] = (expires_at, str(value))
            return value

    def delete_prefix(self, prefix: str) -> None:
        client = self._get_client()
        if client is not None:
            try:
                for key in client.scan_iter(match=f"{prefix}*", count=200):
                    client.delete(key)
            except RedisError as exc:
                self._degrade(exc)
        with self._lock:
            for key in [k for k in self._memory if k.startswith(prefix)]:
                self._memory.pop(key, None)


_cache: Cache | None = None


def get_cache() -> Cache:
    global _cache
    if _cache is None:
        _cache = Cache()
    return _cache
