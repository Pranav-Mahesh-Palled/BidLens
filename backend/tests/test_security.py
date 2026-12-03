from types import SimpleNamespace
from starlette.datastructures import Headers

from app.core.config import Settings
from app.core.security import InMemoryRateLimiter, extract_client_ip


def _make_request(headers: dict[str, str] | None = None, client_host: str | None = "127.0.0.1"):
    return SimpleNamespace(
        headers=Headers(headers or {}),
        client=SimpleNamespace(host=client_host) if client_host is not None else None,
    )


def test_default_config_disables_proxy_header_trust():
    assert Settings().trust_proxy_headers is False


def test_cf_connecting_ip_valid_ipv4_and_ipv6_in_production():
    req_v4 = _make_request({"CF-Connecting-IP": "203.0.113.45"}, client_host="10.0.0.2")
    assert extract_client_ip(req_v4, trust_proxy_headers=True) == "203.0.113.45"

    req_v6 = _make_request({"CF-Connecting-IP": "2001:0db8:85a3::8a2e:0370:7334"}, client_host="10.0.0.2")
    assert extract_client_ip(req_v6, trust_proxy_headers=True) == "2001:db8:85a3::8a2e:370:7334"


def test_cf_connecting_ip_rejects_malformed_and_comma_separated():
    req_bad = _make_request({"CF-Connecting-IP": "not-an-ip"}, client_host="10.0.0.2")
    assert extract_client_ip(req_bad, trust_proxy_headers=True) == "10.0.0.2"

    req_comma = _make_request({"CF-Connecting-IP": "203.0.113.1, 203.0.113.2"}, client_host="10.0.0.2")
    assert extract_client_ip(req_comma, trust_proxy_headers=True) == "10.0.0.2"


def test_missing_cf_connecting_ip_and_forged_xff_ignored():
    req_xff = _make_request({"X-Forwarded-For": "198.51.100.77, 10.0.0.1"}, client_host="10.0.0.2")
    assert extract_client_ip(req_xff, trust_proxy_headers=True) == "10.0.0.2"

    req_none = _make_request({}, client_host=None)
    assert extract_client_ip(req_none, trust_proxy_headers=True) == "unknown"


def test_local_dev_ignores_proxy_headers_even_if_valid():
    req = _make_request(
        {"CF-Connecting-IP": "203.0.113.45", "X-Forwarded-For": "198.51.100.77"},
        client_host="127.0.0.1",
    )
    assert extract_client_ip(req, trust_proxy_headers=False) == "127.0.0.1"


def test_rate_limiter_cannot_be_bypassed_by_forged_xff():
    limiter = InMemoryRateLimiter(max_requests_per_minute=1, trust_proxy_headers=True)
    r1 = _make_request({"X-Forwarded-For": "1.1.1.1"}, client_host="10.0.0.2")
    r2 = _make_request({"X-Forwarded-For": "2.2.2.2"}, client_host="10.0.0.2")
    limiter.check(r1)
    try:
        limiter.check(r2)
        assert False, "Expected RateLimitError when X-Forwarded-For is spoofed"
    except Exception as exc:
        assert "RateLimitError" in type(exc).__name__
