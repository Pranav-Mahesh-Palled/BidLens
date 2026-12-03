import json
from app.api.routes import get_extraction_provider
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


class SyntheticE2EProvider:
    async def extract(self, tender_pdf, amendment_pdf):
        assert tender_pdf.page_count == 2
        assert amendment_pdf is not None and amendment_pdf.page_count == 1
        return LLMExtractionResult(
            tender_metadata=TenderMetadata(
                tender_reference="SYNTH/E2E/2026/09",
                tender_title="Synthetic Goods Tender for Lab Workstations",
                procuring_entity="Synthetic Central Institute",
                submission_deadline="28-10-2026 11:00:00",
                deadline_extension_type="Corrigendum-related extension",
            ),
            requirements=[
                LLMExtractedRequirement(
                    requirement_id="REQ-TURN",
                    category=RequirementCategory.FINANCIAL,
                    description="Minimum average annual turnover of Rs. 40 Lakh",
                    threshold_or_condition="Rs. 40 Lakh",
                    numeric_value=40.0,
                    currency="INR",
                    unit="Lakh",
                    mandatory_status=MandatoryStatus.MANDATORY,
                    comparison_field=ComparisonField.MIN_ANNUAL_TURNOVER,
                    operator=ComparisonOperator.GTE,
                    relevant_period="Last 3 FYs",
                    source_document=DocumentKind.ORIGINAL_TENDER,
                    page_number=1,
                    supporting_quote="Minimum average annual turnover of Rs. 40 Lakh over last 3 FYs.",
                    confidence=0.95,
                ),
                LLMExtractedRequirement(
                    requirement_id="REQ-EXP",
                    category=RequirementCategory.EXPERIENCE,
                    description="Minimum 3 years relevant supply experience",
                    threshold_or_condition="3 years",
                    numeric_value=3.0,
                    unit="years",
                    mandatory_status=MandatoryStatus.MANDATORY,
                    comparison_field=ComparisonField.MIN_YEARS_EXPERIENCE,
                    operator=ComparisonOperator.GTE,
                    relevant_period="Last 3 FYs",
                    source_document=DocumentKind.ORIGINAL_TENDER,
                    page_number=2,
                    supporting_quote="Bidder must have 3 years of relevant supply experience.",
                    confidence=0.92,
                ),
            ],
            amendment_changes=[
                LLMExtractedChange(
                    change_id="CHG-CLAR",
                    change_type=ChangeClassification.CLARIFICATION,
                    summary="Payment terms clarification",
                    amended_quote="Clarification: 100% payment within 30 days of installation.",
                    amendment_page_number=1,
                    explanation="Clarifies existing payment schedule without changing eligibility.",
                    potential_impact="No eligibility impact; note payment cycle.",
                    confidence=0.9,
                ),
                LLMExtractedChange(
                    change_id="CHG-TECH",
                    change_type=ChangeClassification.TECHNICAL_CHANGED,
                    summary="RAM module configuration updated",
                    original_quote="64GB DDR5 RAM with 16 free DIMMs.",
                    original_page_number=2,
                    amended_quote="Previous Clause: 64GB DDR5 RAM with 16 free DIMMs. Amendment Clause: 2 x 32GB DDR5 modules.",
                    amendment_page_number=1,
                    explanation="Removes 16 free DIMMs constraint and specifies 2 x 32GB modules.",
                    potential_impact="Confirm OEM configuration matches 2 x 32GB modules.",
                    confidence=0.94,
                    manual_review_required=True,
                ),
            ],
        )


def test_end_to_end_synthetic_tender_workflow(client):
    app.dependency_overrides[get_extraction_provider] = lambda: SyntheticE2EProvider()

    orig_pdf = make_searchable_pdf([
        "SYNTH/E2E/2026/09: Minimum average annual turnover of Rs. 40 Lakh over last 3 FYs.",
        "Bidder must have 3 years of relevant supply experience. Spec: 64GB DDR5 RAM with 16 free DIMMs.",
    ])
    corr_pdf = make_searchable_pdf([
        "Clarification: 100% payment within 30 days of installation. Previous Clause: 64GB DDR5 RAM with 16 free DIMMs. Amendment Clause: 2 x 32GB DDR5 modules."
    ])
    profile = {
        "company_name": "Synthetic MSME Supplier",
        "supplier_role": "manufacturer",
        "annual_turnover_by_fy": {
            "2022-23": 4500000,
            "2023-24": 5000000,
            "2024-25": 5500000,
        },
        "currency": "INR",
        "years_experience": 2,
        "gst_registered": True,
        "udyam_registered": True,
        "udyam_category": "small",
    }

    resp = client.post(
        "/api/analyze",
        files={
            "tender_pdf": ("synthetic_orig.pdf", orig_pdf, "application/pdf"),
            "amendment_pdf": ("synthetic_corr.pdf", corr_pdf, "application/pdf"),
        },
        data={"company_profile": json.dumps(profile)},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["evidence_summary"]["verified_requirements"] == 2
    assert data["evidence_summary"]["verified_changes"] == 2
    statuses = {c["requirement_id"]: c["status"] for c in data["profile_comparisons"]}
    assert statuses["REQ-TURN"] == "MEETS_DECLARED_PROFILE"
    assert statuses["REQ-EXP"] == "POTENTIAL_GAP"
    assert len(data["action_checklist"]) >= 2
