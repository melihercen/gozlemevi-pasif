"""Hız sınırlama ve istemci IP çözümleme yardımcıları."""

from __future__ import annotations

import os
import threading
import time
from collections import defaultdict, deque

from fastapi import Request

TRUST_PROXY = os.getenv("TRUST_PROXY", "0") == "1"
RATE_LIMIT = int(os.getenv("RATE_LIMIT_SCANS", "40"))
RATE_WINDOW_SECONDS = int(os.getenv("RATE_WINDOW_SECONDS", "900"))
REPORT_RATE_LIMIT = int(os.getenv("RATE_LIMIT_REPORTS", "120"))
REPORT_RATE_WINDOW_SECONDS = int(os.getenv("RATE_WINDOW_REPORTS", "3600"))


class SlidingWindowLimiter:
    """Bellek içi, IP başına kayan pencere hız sınırlayıcı."""

    def __init__(self, limit: int, window_seconds: int) -> None:
        self.limit = limit
        self.window = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()
        self._last_sweep = time.monotonic()

    def check(self, key: str) -> tuple[bool, int]:
        """(izin_var_mi, yeniden_deneme_saniyesi) döndürür."""
        now = time.monotonic()
        with self._lock:
            bucket = self._hits[key]
            cutoff = now - self.window
            while bucket and bucket[0] < cutoff:
                bucket.popleft()

            if len(bucket) >= self.limit:
                retry_after = max(1, int(bucket[0] + self.window - now) + 1)
                return False, retry_after

            bucket.append(now)
            self._sweep(now)
            return True, 0

    def _sweep(self, now: float) -> None:
        if now - self._last_sweep < 300:
            return
        self._last_sweep = now
        cutoff = now - self.window
        empty: list[str] = []
        for key, bucket in self._hits.items():
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if not bucket:
                empty.append(key)
        for key in empty:
            del self._hits[key]


limiter = SlidingWindowLimiter(RATE_LIMIT, RATE_WINDOW_SECONDS)
report_limiter = SlidingWindowLimiter(REPORT_RATE_LIMIT, REPORT_RATE_WINDOW_SECONDS)


def client_ip(request: Request) -> str:
    if TRUST_PROXY:
        forwarded = request.headers.get("x-forwarded-for", "")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"
