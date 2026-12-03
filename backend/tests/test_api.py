import json
from app.api.routes import get_extraction_provider
from app.core.errors import AnalysisTimeoutError, RateLimitError, UpstreamAIError
from app.main import app
from app.schemas.tender import (
    ChangeClassification,
    ComparisonField,
    ComparisonOperator,
    DocumentKind,
    LLMExtractedChange,
    LLMExtractedRequirement,
    LLMExtractionResult,
    MandatoryStatus,
    RequirementCategory,
    TenderMetadata,
)
from tests.conftest import make_searchable_pdf


class MockSuccessProvider:
    async def extract(self, tender_pdf, amendment_pdf):
        changes = []
        if amendment_pdf is not None:
            changes.append(
                LLMExtractedChange(
                    change_id="CHG-1",
                    change_type=ChangeClassification.DEADLINE_CHANGED,
                    summary="Submission deadline extended by 7 days",
                    linked_requirement_id="REQ-1",
                    original_quote="Bid End Date: 20-10-2026",
                    original_page_number=1,
                    amended_quote="Extended Bid End Date: 27-10-2026",
                    amendment_page_number=1,
                    explanation="Corrigendum extends bid end date from 20-10-2026 to 27-10-2026.",
                    potential_impact="Verify EMD/BG validity window matches extended date.",
                    confidence=0.95,
                )
            )
        return LLMExtractionResult(
            tender_metadata=TenderMetadata(
                tender_reference="SYNTH/2026/001",
                tender_title="Synthetic Lab Server Supply",
                procuring_entity="Synthetic Institute",
            ),
            requirements=[
                LLMExtractedRequirement(
                    requirement_id="REQ-1",
                    category=RequirementCategory.DEADLINE,
                    description="Bid submission deadline",
                    threshold_or_condition="20-10-2026",
                    mandatory_status=MandatoryStatus.MANDATORY,
                    comparison_field=ComparisonField.NONE,
                    operator=ComparisonOperator.MANUAL_REVIEW,
                    relevant_period="Last 3 FYs",
                    source_document=DocumentKind.ORIGINAL_TENDER,
                    page_number=1,
                    supporting_quote="Bid End Date: 20-10-2026",
                    confidence=0.95,
                ),
                LLMExtractedRequirement(
                    requirement_id="REQ-2",
                    category=RequirementCategory.FINANCIAL,
                    description="Minimum average annual turnover of Rs. 50 Lakh",
                    threshold_or_condition="Rs. 50 Lakh",
                    numeric_value=50.0,
                    currency="INR",
                    unit="Lakh",
                    mandatory_status=MandatoryStatus.MANDATORY,
                    comparison_field=ComparisonField.MIN_ANNUAL_TURNOVER,
                    operator=ComparisonOperator.GTE,
                    relevant_period="Last 3 FYs",
                    source_document=DocumentKind.ORIGINAL_TENDER,
                    page_number=1,
                    supporting_quote="Minimum average annual turnover of Rs. 50 Lakh",
                    confidence=0.94,
                ),
            ],
            amendment_changes=changes,
        )


def test_health_endpoint(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "configured_model" in data
    assert "gemini_api_key" not in json.dumps(data).lower()


def test_analyze_base_and_corrigendum_with_mock_gemini(client):
    app.dependency_overrides[get_extraction_provider] = lambda: MockSuccessProvider()

    orig = make_searchable_pdf([
        "Bid End Date: 20-10-2026. Minimum average annual turnover of Rs. 50 Lakh."
    ])
    corr = make_searchable_pdf([
        "Corrigendum-1: Extended Bid End Date: 27-10-2026."
    ])
    profile = {
        "company_name": "Synthetic Supplier",
        "supplier_role": "manufacturer",
        "annual_turnover_by_fy": {
            "2022-23": 5500000,
            "2023-24": 6000000,
            "2024-25": 6500000,
        },
        "currency": "INR",
    }

    resp = client.post(
        "/api/analyze",
        files={
            "tender_pdf": ("orig.pdf", orig, "application/pdf"),
            "amendment_pdf": ("corr.pdf", corr, "application/pdf"),
        },
        data={"company_profile": json.dumps(profile)},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["evidence_summary"]["verified_requirements"] == 2
    assert body["evidence_summary"]["verified_changes"] == 1
    assert body["amendment_changes"][0]["change_type"] == "DEADLINE_CHANGED"
    statuses = {c["requirement_id"]: c["status"] for c in body["profile_comparisons"]}
    assert statuses["REQ-2"] == "MEETS_DECLARED_PROFILE"


def test_analyze_scanned_pdf_returns_422(client):
    app.dependency_overrides[get_extraction_provider] = lambda: MockSuccessProvider()
    scanned = make_searchable_pdf(["   "])
    resp = client.post(
        "/api/analyze",
        files={"tender_pdf": ("scan.pdf", scanned, "application/pdf")},
        data={"company_profile": "{}"},
    )
    assert resp.status_code == 422
    assert "searchable pdf" in resp.json()["detail"].lower()


def test_analyze_provider_errors(client):
    class ErrorProvider:
        def __init__(self, err):
            self.err = err

        async def extract(self, tender_pdf, amendment_pdf):
            raise self.err

    orig = make_searchable_pdf(["Searchable tender text for error-path testing."])

    for err, expected_code in [
        (RateLimitError(), 429),
        (UpstreamAIError("Malformed output"), 502),
        (AnalysisTimeoutError(), 504),
    ]:
        app.dependency_overrides[get_extraction_provider] = lambda e=err: ErrorProvider(e)
        resp = client.post(
            "/api/analyze",
            files={"tender_pdf": ("orig.pdf", orig, "application/pdf")},
            data={"company_profile": "{}"},
        )
        assert resp.status_code == expected_code


def test_oversized_original_and_amendment_uploads_rejected_early(client, monkeypatch):
    from app.core.config import Settings, get_settings

    small_settings = Settings(max_upload_mb=1, max_combined_upload_mb=1)
    app.dependency_overrides[get_settings] = lambda: small_settings
    app.dependency_overrides[get_extraction_provider] = lambda: MockSuccessProvider()

    oversized = b"%PDF-1.4\n" + (b"A" * (1024 * 1024 + 100))
    resp = client.post(
        "/api/analyze",
        files={"tender_pdf": ("huge.pdf", oversized, "application/pdf")},
        data={"company_profile": "{}"},
    )
    assert resp.status_code == 413

    valid_small = make_searchable_pdf(["Valid searchable original tender text for combined limit test."])
    resp2 = client.post(
        "/api/analyze",
        files={
            "tender_pdf": ("orig.pdf", valid_small, "application/pdf"),
            "amendment_pdf": ("huge_corr.pdf", oversized, "application/pdf"),
        },
        data={"company_profile": "{}"},
    )
    assert resp2.status_code == 413


def test_rate_limiter_uses_cf_connecting_ip_and_ignores_forged_xff(client):
    from app.api.routes import get_rate_limiter
    from app.core.security import InMemoryRateLimiter

    strict_limiter = InMemoryRateLimiter(max_requests_per_minute=1, trust_proxy_headers=True)
    app.dependency_overrides[get_rate_limiter] = lambda: strict_limiter
    app.dependency_overrides[get_extraction_provider] = lambda: MockSuccessProvider()

    orig = make_searchable_pdf(["Bid End Date: 20-10-2026. Minimum average annual turnover of Rs. 50 Lakh."])
    r1 = client.post(
        "/api/analyze",
        headers={"CF-Connecting-IP": "203.0.113.10", "X-Forwarded-For": "198.51.100.1"},
        files={"tender_pdf": ("orig.pdf", orig, "application/pdf")},
        data={"company_profile": "{}"},
    )
    assert r1.status_code == 200

    # Rotating X-Forwarded-For must NOT bypass CF-Connecting-IP rate limit
    r2 = client.post(
        "/api/analyze",
        headers={"CF-Connecting-IP": "203.0.113.10", "X-Forwarded-For": "198.51.100.2"},
        files={"tender_pdf": ("orig.pdf", orig, "application/pdf")},
        data={"company_profile": "{}"},
    )
    assert r2.status_code == 429
