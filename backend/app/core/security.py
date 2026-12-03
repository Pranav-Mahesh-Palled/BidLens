from collections import defaultdict, deque
import time
from fastapi import Request

from app.core.errors import RateLimitError


def extract_client_ip(request: Request, trust_proxy_headers: bool = True) -> str:
    """Resolve client IP from X-Forwarded-For when behind a reverse proxy (e.g. Render), falling back to socket host."""
    if trust_proxy_headers:
        xff = request.headers.get("x-forwarded-for", "")
        if xff:
            first = xff.split(",")[0].strip()
            if first:
                return first
    return request.client.host if request.client else "unknown"


class InMemoryRateLimiter:
    """Per-instance in-memory sliding-window rate limiter.

    Limitation: Because MVP has no Redis/database, counters are local to a single
    backend worker/instance; scaling to multiple instances would divide limits per worker.
    """

    def __init__(self, max_requests_per_minute: int, trust_proxy_headers: bool = True) -> None:
        self.max_requests = max_requests_per_minute
        self.trust_proxy_headers = trust_proxy_headers
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, request: Request) -> None:
        if self.max_requests <= 0:
            return
        client_ip = extract_client_ip(request, self.trust_proxy_headers)
        now = time.monotonic()
        cutoff = now - 60.0

        # Prune expired timestamps and stale keys to bound memory
        stale_keys = []
        for ip, dq in self._hits.items():
            while dq and dq[0] < cutoff:
                dq.popleft()
            if not dq and ip != client_ip:
                stale_keys.append(ip)
        for ip in stale_keys:
            del self._hits[ip]

        bucket = self._hits[client_ip]
        if len(bucket) >= self.max_requests:
            raise RateLimitError(
                f"Too many analysis requests ({self.max_requests}/min limit). Please wait and retry."
            )
        bucket.append(now)

    def reset(self) -> None:
        self._hits.clear()
