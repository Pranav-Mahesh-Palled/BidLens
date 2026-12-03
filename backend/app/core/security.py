from collections import defaultdict, deque
import ipaddress
import time
from fastapi import Request

from app.core.errors import RateLimitError


def _parse_single_ip(raw: str | None) -> str | None:
    """Validate that a header value is a single, well-formed IPv4 or IPv6 address."""
    if not raw:
        return None
    candidate = raw.strip()
    if not candidate or "," in candidate or any(ch.isspace() for ch in candidate):
        return None
    try:
        return str(ipaddress.ip_address(candidate))
    except ValueError:
        return None


def extract_client_ip(request: Request, trust_proxy_headers: bool = False) -> str:
    """Resolve client IP conservatively for per-instance rate limiting.

    Deployment trust assumption (Render + Cloudflare):
    Render routes public traffic through Cloudflare, which sets the single-value
    `CF-Connecting-IP` header. In production (`TRUST_PROXY_HEADERS=true`), we accept
    `CF-Connecting-IP` ONLY if it parses as a single valid IPv4/IPv6 address via
    `ipaddress.ip_address`. We intentionally do NOT fall back to `X-Forwarded-For`
    (which can carry client-spoofed entries) or `True-Client-IP`.
    In local development (`trust_proxy_headers=False` by default), all proxy headers
    are ignored and `request.client.host` is used directly.
    """
    if trust_proxy_headers:
        cf_ip = _parse_single_ip(request.headers.get("cf-connecting-ip"))
        if cf_ip is not None:
            return cf_ip
    return request.client.host if request.client else "unknown"


class InMemoryRateLimiter:
    """Per-instance in-memory sliding-window rate limiter.

    Limitation: Because MVP has no Redis/database, counters are local to a single
    backend worker/instance; scaling to multiple instances would divide limits per worker.
    """

    def __init__(self, max_requests_per_minute: int, trust_proxy_headers: bool = False) -> None:
        self.max_requests = max_requests_per_minute
        self.trust_proxy_headers = trust_proxy_headers
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, request: Request) -> None:
        if self.max_requests <= 0:
            return
        client_ip = extract_client_ip(request, self.trust_proxy_headers)
        now = time.monotonic()
        cutoff = now - 60.0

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
