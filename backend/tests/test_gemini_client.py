import asyncio
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from types import SimpleNamespace
import pytest
from google.genai import errors as genai_errors

from app.core.config import Settings
from app.core.errors import AnalysisTimeoutError, RateLimitError, UpstreamAIError
from app.services.gemini_client import GeminiExtractionProvider, parse_retry_after
from app.services.pdf_extraction import ExtractedPDF


def _sample_pdf() -> ExtractedPDF:
    return ExtractedPDF(
        filename="sample.pdf",
        page_count=1,
        pages={1: "Sample searchable tender text on page 1."},
        total_chars=40,
    )


def _valid_json_payload() -> str:
    return (
        '{"tender_metadata": {"tender_reference": "SYNTH/RETRY/1"}, '
        '"requirements": [], "amendment_changes": [], "warnings": []}'
    )


def _api_error(code: int, message: str, retry_after: str | None = None) -> genai_errors.APIError:
    headers = {"Retry-After": retry_after} if retry_after is not None else {}
    resp = SimpleNamespace(headers=headers) if headers else None
    return genai_errors.APIError(code, {"error": {"code": code, "message": message}}, response=resp)


@pytest.mark.anyio
async def test_missing_api_key_raises_upstream_error():
    provider = GeminiExtractionProvider(Settings(gemini_api_key=""))
    with pytest.raises(UpstreamAIError) as exc:
        await provider.extract(_sample_pdf(), None)
    assert "GEMINI_API_KEY" in exc.value.message


@pytest.mark.anyio
async def test_503_once_then_second_attempt_succeeds(monkeypatch):
    sleeps: list[float] = []

    async def fake_sleep(sec: float) -> None:
        sleeps.append(sec)

    provider = GeminiExtractionProvider(
        Settings(gemini_api_key="dummy-key"),
        sleep_fn=fake_sleep,
        jitter_fn=lambda _d: 0.25,
    )
    calls = 0

    def fake_call(_prompt: str) -> str:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise _api_error(503, "Model experiencing high demand")
        return _valid_json_payload()

    monkeypatch.setattr(provider, "_call_sync", fake_call)
    res = await provider.extract(_sample_pdf(), None)
    assert calls == 2
    assert sleeps == [1.25]
    assert res.tender_metadata.tender_reference == "SYNTH/RETRY/1"


@pytest.mark.anyio
async def test_two_503_failures_then_third_attempt_succeeds(monkeypatch):
    sleeps: list[float] = []

    async def fake_sleep(sec: float) -> None:
        sleeps.append(sec)

    provider = GeminiExtractionProvider(
        Settings(gemini_api_key="dummy-key"),
        sleep_fn=fake_sleep,
        jitter_fn=lambda _d: 0.1,
    )
    calls = 0

    def fake_call(_prompt: str) -> str:
        nonlocal calls
        calls += 1
        if calls < 3:
            raise _api_error(503, "UNAVAILABLE")
        return _valid_json_payload()

    monkeypatch.setattr(provider, "_call_sync", fake_call)
    res = await provider.extract(_sample_pdf(), None)
    assert calls == 3
    assert sleeps == [1.1, 2.1]
    assert res.tender_metadata.tender_reference == "SYNTH/RETRY/1"


@pytest.mark.anyio
async def test_three_consecutive_503_failures_exhausts_retries(monkeypatch):
    sleeps: list[float] = []

    async def fake_sleep(sec: float) -> None:
        sleeps.append(sec)

    provider = GeminiExtractionProvider(
        Settings(gemini_api_key="dummy-key"),
        sleep_fn=fake_sleep,
        jitter_fn=lambda _d: 0.0,
    )
    calls = 0

    def fake_call(_prompt: str) -> str:
        nonlocal calls
        calls += 1
        raise _api_error(503, "Service unavailable")

    monkeypatch.setattr(provider, "_call_sync", fake_call)
    with pytest.raises(UpstreamAIError) as exc:
        await provider.extract(_sample_pdf(), None)
    assert calls == 3
    assert sleeps == [1.0, 2.0]
    assert exc.value.status_code == 503
    assert "temporarily unavailable" in exc.value.message.lower()


@pytest.mark.anyio
async def test_transient_429_followed_by_success(monkeypatch):
    sleeps: list[float] = []

    async def fake_sleep(sec: float) -> None:
        sleeps.append(sec)

    provider = GeminiExtractionProvider(
        Settings(gemini_api_key="dummy-key"),
        sleep_fn=fake_sleep,
        jitter_fn=lambda _d: 0.0,
    )
    calls = 0

    def fake_call(_prompt: str) -> str:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise _api_error(429, "Too many requests, please slow down")
        return _valid_json_payload()

    monkeypatch.setattr(provider, "_call_sync", fake_call)
    res = await provider.extract(_sample_pdf(), None)
    assert calls == 2
    assert sleeps == [1.0]
    assert res.tender_metadata.tender_reference == "SYNTH/RETRY/1"


@pytest.mark.anyio
async def test_permanent_quota_exhaustion_does_not_retry(monkeypatch):
    sleeps: list[float] = []

    async def fake_sleep(sec: float) -> None:
        sleeps.append(sec)

    provider = GeminiExtractionProvider(Settings(gemini_api_key="dummy-key"), sleep_fn=fake_sleep)
    calls = 0

    def fake_call(_prompt: str) -> str:
        nonlocal calls
        calls += 1
        raise _api_error(429, "You exceeded your current quota, please check your plan and billing details.")

    monkeypatch.setattr(provider, "_call_sync", fake_call)
    with pytest.raises(RateLimitError) as exc:
        await provider.extract(_sample_pdf(), None)
    assert calls == 1
    assert sleeps == []
    assert "quota" in exc.value.message.lower()


@pytest.mark.anyio
async def test_invalid_credentials_does_not_retry(monkeypatch):
    provider = GeminiExtractionProvider(Settings(gemini_api_key="dummy-key"))
    calls = 0

    def fake_call(_prompt: str) -> str:
        nonlocal calls
        calls += 1
        raise _api_error(401, "API key not valid")

    monkeypatch.setattr(provider, "_call_sync", fake_call)
    with pytest.raises(UpstreamAIError) as exc:
        await provider.extract(_sample_pdf(), None)
    assert calls == 1
    assert exc.value.code == "upstream_auth_error"


@pytest.mark.anyio
async def test_invalid_model_identifier_does_not_retry(monkeypatch):
    provider = GeminiExtractionProvider(Settings(gemini_api_key="dummy-key", gemini_model="bad-model"))
    calls = 0

    def fake_call(_prompt: str) -> str:
        nonlocal calls
        calls += 1
        raise _api_error(404, "Model not found")

    monkeypatch.setattr(provider, "_call_sync", fake_call)
    with pytest.raises(UpstreamAIError) as exc:
        await provider.extract(_sample_pdf(), None)
    assert calls == 1
    assert exc.value.code == "upstream_model_not_found"


@pytest.mark.anyio
async def test_retry_after_seconds_and_excessive_wait_aborts(monkeypatch):
    sleeps: list[float] = []

    async def fake_sleep(sec: float) -> None:
        sleeps.append(sec)

    provider = GeminiExtractionProvider(
        Settings(gemini_api_key="dummy-key"),
        max_retry_wait_seconds=10.0,
        sleep_fn=fake_sleep,
    )
    calls = 0

    def fake_call(_prompt: str) -> str:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise _api_error(503, "Overloaded", retry_after="4")
        return _valid_json_payload()

    monkeypatch.setattr(provider, "_call_sync", fake_call)
    await provider.extract(_sample_pdf(), None)
    assert sleeps == [4.0]

    # Excessive Retry-After > max_retry_wait_seconds stops retrying immediately
    sleeps.clear()
    calls = 0

    def fake_long_wait(_prompt: str) -> str:
        nonlocal calls
        calls += 1
        raise _api_error(503, "Overloaded", retry_after="60")

    monkeypatch.setattr(provider, "_call_sync", fake_long_wait)
    with pytest.raises(UpstreamAIError):
        await provider.extract(_sample_pdf(), None)
    assert calls == 1
    assert sleeps == []


def test_retry_after_http_date_and_malformed_parsing():
    now = datetime(2026, 12, 7, 15, 0, 0, tzinfo=timezone.utc)
    future_hdr = format_datetime(now + timedelta(seconds=7), usegmt=True)
    parsed_date = parse_retry_after(future_hdr, now_utc=now)
    assert parsed_date is not None and abs(parsed_date - 7.0) < 0.01

    assert parse_retry_after("not-a-valid-date", now_utc=now) is None
    assert parse_retry_after("NaN", now_utc=now) is None


@pytest.mark.anyio
async def test_malformed_retry_after_falls_back_to_backoff(monkeypatch):
    sleeps: list[float] = []

    async def fake_sleep(sec: float) -> None:
        sleeps.append(sec)

    provider = GeminiExtractionProvider(
        Settings(gemini_api_key="dummy-key"),
        sleep_fn=fake_sleep,
        jitter_fn=lambda _d: 0.2,
    )
    calls = 0

    def fake_call(_prompt: str) -> str:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise _api_error(503, "Overloaded", retry_after="invalid-header")
        return _valid_json_payload()

    monkeypatch.setattr(provider, "_call_sync", fake_call)
    await provider.extract(_sample_pdf(), None)
    assert calls == 2
    assert sleeps == [1.2]


@pytest.mark.anyio
async def test_cancellation_propagates_and_timeout_raises_504(monkeypatch):
    provider = GeminiExtractionProvider(Settings(gemini_api_key="dummy-key", request_timeout_seconds=1))

    async def cancelled_to_thread(_fn, _prompt):
        raise asyncio.CancelledError()

    monkeypatch.setattr(asyncio, "to_thread", cancelled_to_thread)
    with pytest.raises(asyncio.CancelledError):
        await provider.extract(_sample_pdf(), None)

    async def slow_to_thread(_fn, _prompt):
        await asyncio.sleep(2)
        return _valid_json_payload()

    monkeypatch.setattr(asyncio, "to_thread", slow_to_thread)
    with pytest.raises(AnalysisTimeoutError):
        await provider.extract(_sample_pdf(), None)


@pytest.mark.anyio
async def test_gemini_invalid_structured_output_does_not_retry(monkeypatch):
    provider = GeminiExtractionProvider(Settings(gemini_api_key="dummy-key"))
    calls = 0

    def bad_json(_prompt: str) -> str:
        nonlocal calls
        calls += 1
        return "{not-valid-json"

    monkeypatch.setattr(provider, "_call_sync", bad_json)
    with pytest.raises(UpstreamAIError) as exc:
        await provider.extract(_sample_pdf(), None)
    assert calls == 1
    assert "malformed" in exc.value.message.lower()
