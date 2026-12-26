"""Free in-memory rate limiting for small local-business tools.

No Redis, no server, no dependencies. Use this in front of any future
API/form handler (booking enquiry, quote request, OTP, login) so one
visitor cannot flood a small shop's tool. For a public multi-instance
deployment, put the CDN/WAF rate limit in front as well; this limiter
is per-process and resets on restart, which is fine for a single small
instance and honest about its limit.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from threading import Lock


@dataclass
class RateLimitResult:
    allowed: bool
    remaining: int
    retry_after_seconds: float


@dataclass
class TokenBucketLimiter:
    """Token bucket: burst up to ``capacity``, refill ``refill_per_second``.

    Example (booking form): capacity=5, refill_per_second=5/60 allows a
    burst of 5 enquiries then about 5 per minute per key (IP/phone).
    """

    capacity: int = 10
    refill_per_second: float = 10 / 60
    _buckets: dict[str, tuple[float, float]] = field(default_factory=dict)
    _lock: Lock = field(default_factory=Lock)

    def allow(self, key: str, cost: float = 1.0, now: float | None = None) -> RateLimitResult:
        if cost <= 0:
            raise ValueError("cost must be positive")
        now = time.monotonic() if now is None else now
        with self._lock:
            tokens, updated = self._buckets.get(key, (float(self.capacity), now))
            tokens = min(float(self.capacity), tokens + max(0.0, now - updated) * self.refill_per_second)
            if tokens >= cost:
                tokens -= cost
                self._buckets[key] = (tokens, now)
                return RateLimitResult(True, int(tokens), 0.0)
            self._buckets[key] = (tokens, now)
            retry = (cost - tokens) / self.refill_per_second if self.refill_per_second > 0 else float("inf")
            return RateLimitResult(False, int(tokens), retry)

    def prune(self, max_keys: int = 10000) -> None:
        """Load shedding for memory: drop oldest buckets if key flood grows."""
        with self._lock:
            if len(self._buckets) <= max_keys:
                return
            for key in sorted(self._buckets, key=lambda k: self._buckets[k][1])[: len(self._buckets) - max_keys]:
                del self._buckets[key]
