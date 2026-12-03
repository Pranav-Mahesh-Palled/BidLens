from collections import defaultdict, deque
import time
from fastapi import Request

from app.core.errors import RateLimitError


class InMemoryRateLimiter:
    """Simple per-IP sliding-window rate limiter for stateless MVP protection."""

    def __init__(self, max_requests_per_minute: int) -> None:
        self.max_requests = max_requests_per_minute
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, request: Request) -> None:
        if self.max_requests <= 0:
            return
        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        cutoff = now - 60.0
        bucket = self._hits[client_ip]
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            raise RateLimitError(
                f"Too many analysis requests ({self.max_requests}/min limit). Please wait and retry."
            )
        bucket.append(now)

    def reset(self) -> None:
        self._hits.clear()
