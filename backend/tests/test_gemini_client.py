import asyncio
import pytest
from google.genai import errors as genai_errors

from app.core.config import Settings
from app.core.errors import AnalysisTimeoutError, RateLimitError, UpstreamAIError
from app.services.gemini_client import GeminiExtractionProvider
from app.services.pdf_extraction import ExtractedPDF


def _sample_pdf() -> ExtractedPDF:
    return ExtractedPDF(
        filename="sample.pdf",
        page_count=1,
        pages={1: "Sample searchable tender text on page 1."},
        total_chars=40,
    )


@pytest.mark.anyio
async def test_missing_api_key_raises_upstream_error():
    provider = GeminiExtractionProvider(Settings(gemini_api_key=""))
    with pytest.raises(UpstreamAIError) as exc:
        await provider.extract(_sample_pdf(), None)
    assert "GEMINI_API_KEY" in exc.value.message


@pytest.mark.anyio
async def test_gemini_429_maps_to_rate_limit_error(monkeypatch):
    provider = GeminiExtractionProvider(Settings(gemini_api_key="dummy-key"))

    def fake_call(_prompt: str) -> str:
        raise genai_errors.APIError(429, {"error": {"code": 429, "message": "Quota exceeded"}})

    monkeypatch.setattr(provider, "_call_sync", fake_call)
    with pytest.raises(RateLimitError):
        await provider.extract(_sample_pdf(), None)


@pytest.mark.anyio
async def test_gemini_503_maps_to_upstream_error(monkeypatch):
    provider = GeminiExtractionProvider(Settings(gemini_api_key="dummy-key"))

    def fake_call(_prompt: str) -> str:
        raise genai_errors.APIError(503, {"error": {"code": 503, "message": "Service unavailable"}})

    monkeypatch.setattr(provider, "_call_sync", fake_call)
    with pytest.raises(UpstreamAIError) as exc:
        await provider.extract(_sample_pdf(), None)
    assert "503" in exc.value.message


@pytest.mark.anyio
async def test_gemini_timeout_maps_to_504_error(monkeypatch):
    provider = GeminiExtractionProvider(Settings(gemini_api_key="dummy-key", request_timeout_seconds=1))

    async def slow_to_thread(_fn, _prompt):
        await asyncio.sleep(2)
        return "{}"

    monkeypatch.setattr(asyncio, "to_thread", slow_to_thread)
    with pytest.raises(AnalysisTimeoutError):
        await provider.extract(_sample_pdf(), None)


@pytest.mark.anyio
async def test_gemini_invalid_structured_output_raises_upstream_error(monkeypatch):
    provider = GeminiExtractionProvider(Settings(gemini_api_key="dummy-key"))
    monkeypatch.setattr(provider, "_call_sync", lambda _prompt: "{not-valid-json")
    with pytest.raises(UpstreamAIError) as exc:
        await provider.extract(_sample_pdf(), None)
    assert "malformed" in exc.value.message.lower()
