import json
import uuid
from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from pydantic import ValidationError

from app.core.config import Settings, get_settings
from app.core.errors import BadRequestError, PayloadTooLargeError, UnprocessableDocumentError
from app.core.security import InMemoryRateLimiter
from app.schemas.tender import (
    AnalysisResponse,
    CompanyProfile,
    EvidenceSummary,
    HealthResponse,
    NumericVerificationStatus,
)
from app.services.evidence_verification import verify_amendment_change, verify_requirement
from app.services.gemini_client import ExtractionProvider, GeminiExtractionProvider
from app.services.pdf_extraction import ExtractedPDF, extract_pdf_pages, read_upload_bounded
from app.services.profile_matching import build_action_checklist, compare_requirement_with_profile


router = APIRouter(prefix="/api", tags=["bidlens"])
_rate_limiter_instance: InMemoryRateLimiter | None = None


def get_rate_limiter(settings: Settings = Depends(get_settings)) -> InMemoryRateLimiter:
    global _rate_limiter_instance
    if _rate_limiter_instance is None or _rate_limiter_instance.max_requests != settings.rate_limit_per_minute:
        _rate_limiter_instance = InMemoryRateLimiter(
            settings.rate_limit_per_minute,
            trust_proxy_headers=settings.trust_proxy_headers,
        )
    return _rate_limiter_instance


def get_extraction_provider(settings: Settings = Depends(get_settings)) -> ExtractionProvider:
    return GeminiExtractionProvider(settings)


@router.get("/health", response_model=HealthResponse)
def health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        version=settings.app_version,
        configured_model=settings.gemini_model,
        gemini_configured=bool(settings.gemini_api_key.strip()),
        max_upload_mb=settings.max_upload_mb,
        max_total_pages=settings.max_total_pages,
    )


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze_tender(
    request: Request,
    tender_pdf: UploadFile = File(...),
    amendment_pdf: UploadFile | None = File(default=None),
    company_profile: str = Form(default="{}"),
    settings: Settings = Depends(get_settings),
    rate_limiter: InMemoryRateLimiter = Depends(get_rate_limiter),
    provider: ExtractionProvider = Depends(get_extraction_provider),
) -> AnalysisResponse:
    rate_limiter.check(request)

    try:
        profile_data = json.loads(company_profile or "{}")
        profile = CompanyProfile.model_validate(profile_data)
    except (json.JSONDecodeError, ValidationError) as exc:
        raise UnprocessableDocumentError("Invalid company_profile JSON payload.") from exc

    tender_bytes = await read_upload_bounded(
        tender_pdf,
        max_bytes=settings.max_upload_bytes,
        label="Original tender PDF",
    )
    extracted_tender: ExtractedPDF = extract_pdf_pages(
        raw_bytes=tender_bytes,
        filename=tender_pdf.filename or "original_tender.pdf",
        max_upload_bytes=settings.max_upload_bytes,
        max_pages=settings.max_total_pages,
        max_extracted_chars=settings.max_extracted_chars,
        content_type=tender_pdf.content_type,
    )

    extracted_amendment: ExtractedPDF | None = None
    if amendment_pdf is not None and (amendment_pdf.filename or "").strip():
        remaining_bytes = min(
            settings.max_upload_bytes,
            max(0, settings.max_combined_upload_bytes - len(tender_bytes)),
        )
        amend_bytes = await read_upload_bounded(
            amendment_pdf,
            max_bytes=remaining_bytes,
            label="Corrigendum/amendment PDF (or combined upload)",
        )
        if not amend_bytes:
            raise BadRequestError("Uploaded amendment PDF is empty.")
        remaining_pages = max(1, settings.max_total_pages - extracted_tender.page_count)
        extracted_amendment = extract_pdf_pages(
            raw_bytes=amend_bytes,
            filename=amendment_pdf.filename or "corrigendum.pdf",
            max_upload_bytes=settings.max_upload_bytes,
            max_pages=remaining_pages,
            max_extracted_chars=settings.max_extracted_chars,
            content_type=amendment_pdf.content_type,
        )
        if extracted_tender.page_count + extracted_amendment.page_count > settings.max_total_pages:
            raise PayloadTooLargeError(
                f"Combined page count exceeds the {settings.max_total_pages}-page limit."
            )

    llm_result = await provider.extract(extracted_tender, extracted_amendment)

    verified_requirements = [
        verify_requirement(req, extracted_tender, extracted_amendment)
        for req in llm_result.requirements
    ]

    verified_changes = (
        [
            verify_amendment_change(ch, extracted_tender, extracted_amendment)
            for ch in llm_result.amendment_changes
        ]
        if extracted_amendment is not None
        else []
    )

    comparisons = [compare_requirement_with_profile(req, profile) for req in verified_requirements]
    checklist = build_action_checklist(comparisons, verified_changes)

    verified_req_count = sum(1 for r in verified_requirements if r.evidence.quote_verified)
    verified_chg_count = sum(1 for c in verified_changes if c.amendment_evidence.quote_verified)
    numeric_applicable = sum(
        1 for r in verified_requirements if r.evidence.numeric_status != NumericVerificationStatus.NOT_APPLICABLE
    )
    numeric_verified = sum(
        1 for r in verified_requirements if r.evidence.numeric_status == NumericVerificationStatus.VERIFIED
    )

    warnings = list(llm_result.warnings)
    if verified_req_count < len(verified_requirements):
        warnings.append(
            "One or more extracted requirements could not be verified verbatim against the cited PDF page and were flagged for manual review."
        )

    return AnalysisResponse(
        analysis_id=str(uuid.uuid4()),
        model_used=settings.gemini_model,
        tender_metadata=llm_result.tender_metadata,
        requirements=verified_requirements,
        amendment_changes=verified_changes,
        profile_comparisons=comparisons,
        action_checklist=checklist,
        evidence_summary=EvidenceSummary(
            total_requirements=len(verified_requirements),
            verified_requirements=verified_req_count,
            unverified_requirements=len(verified_requirements) - verified_req_count,
            numeric_applicable_requirements=numeric_applicable,
            numeric_verified_requirements=numeric_verified,
            total_changes=len(verified_changes),
            verified_changes=verified_chg_count,
        ),
        warnings=warnings,
    )
