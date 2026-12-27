from collections import defaultdict, deque
import ipaddress
import time
from typing import Deque, Dict, Tuple

from fastapi import Request


class InMemoryRateLimiter:
    """Sliding-window in-memory rate limiter keyed by client IP."""

    def __init__(self, max_requests: int = 5, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    def check(self, key: str) -> Tuple[bool, int]:
        """Return (allowed, retry_after_seconds)."""
        now = time.monotonic()
        cutoff = now - self.window_seconds
        bucket = self._hits[key]

        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

        if len(bucket) >= self.max_requests:
            retry_after = max(1, int(self.window_seconds - (now - bucket[0])) + 1)
            return False, retry_after

        bucket.append(now)

        # Opportunistic cleanup to keep memory bounded
        if len(self._hits) > 5000:
            stale_keys = [k for k, v in self._hits.items() if not v or v[-1] <= cutoff]
            for stale in stale_keys:
                self._hits.pop(stale, None)

        return True, 0


def get_client_ip(request: Request) -> str:
    """Safely extract client IP from X-Forwarded-For or socket peer."""
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        candidate = forwarded.split(",")[0].strip()
        try:
            return str(ipaddress.ip_address(candidate))
        except ValueError:
            pass
    if request.client and request.client.host:
        return request.client.host
    return "unknown"
