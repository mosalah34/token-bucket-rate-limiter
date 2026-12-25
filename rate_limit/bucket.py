"""The token bucket.

``capacity`` is the burst: how many tokens can accumulate while nothing is sent.
``refill_per_second`` is the long-term rate. Sending costs tokens, and the bucket
never holds more than ``capacity``.
"""

from __future__ import annotations

from typing import Optional


class RateLimitError(ValueError):
    """Raised for a bad configuration or a clock that goes backwards."""


class Bucket:
    """A token bucket driven by a monotonic clock in seconds."""

    def __init__(
        self,
        capacity: float,
        refill_per_second: float,
        now: float = 0.0,
        tokens: Optional[float] = None,
    ) -> None:
        if capacity <= 0:
            raise RateLimitError("capacity must be > 0")
        if refill_per_second <= 0:
            raise RateLimitError("refill_per_second must be > 0")
        self.capacity = float(capacity)
        self.refill_per_second = float(refill_per_second)
        self._now = float(now)
        self._tokens = self.capacity if tokens is None else min(float(tokens), self.capacity)
        if self._tokens < 0:
            raise RateLimitError("tokens must not be negative")

    # -- state -------------------------------------------------------------

    def _refill(self, now: float) -> None:
        now = float(now)
        if now < self._now:
            raise RateLimitError(
                "time must not go backwards (now=%r, requested=%r)" % (self._now, now)
            )
        elapsed = now - self._now
        if elapsed > 0:
            self._tokens = min(self.capacity, self._tokens + elapsed * self.refill_per_second)
            self._now = now

    def tokens(self, now: Optional[float] = None) -> float:
        """Tokens available at ``now``, after refilling."""
        if now is not None:
            self._refill(now)
        return self._tokens

    # -- decisions ---------------------------------------------------------

    def allow(self, now: Optional[float] = None, cost: float = 1.0) -> bool:
        """Take ``cost`` tokens if there are enough, returning whether it worked."""
        if cost <= 0:
            raise RateLimitError("cost must be > 0")
        if cost > self.capacity:
            raise RateLimitError(
                "cost %r can never fit in a bucket of %r" % (cost, self.capacity)
            )
        if now is not None:
            self._refill(now)
        if self._tokens >= cost:
            self._tokens -= cost
            return True
        return False

    def wait_time(self, now: Optional[float] = None, cost: float = 1.0) -> float:
        """Seconds until ``cost`` tokens would be available; zero if they are now."""
        if cost <= 0:
            raise RateLimitError("cost must be > 0")
        if cost > self.capacity:
            raise RateLimitError(
                "cost %r can never fit in a bucket of %r" % (cost, self.capacity)
            )
        if now is not None:
            self._refill(now)
        if self._tokens >= cost:
            return 0.0
        missing = cost - self._tokens
        return missing / self.refill_per_second

    def reset(self, now: Optional[float] = None) -> None:
        """Fill the bucket back up."""
        if now is not None:
            self._refill(now)
        self._tokens = self.capacity

    def __repr__(self) -> str:
        return "Bucket(capacity=%g, refill_per_second=%g, tokens=%.3f)" % (
            self.capacity,
            self.refill_per_second,
            self._tokens,
        )
