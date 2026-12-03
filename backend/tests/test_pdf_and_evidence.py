import pytest

from app.core.errors import BadRequestError, PayloadTooLargeError, UnprocessableDocumentError
from app.schemas.tender import (
    ChangeClassification,
    ComparisonField,
    ComparisonOperator,
    DocumentKind,
    LLMExtractedChange,
    LLMExtractedRequirement,
    MandatoryStatus,
    RequirementCategory,
)
from app.services.evidence_verification import (
    verify_amendment_change,
    verify_numeric_agreement,
    verify_requirement,
)
from app.services.pdf_extraction import extract_pdf_pages
from tests.conftest import make_searchable_pdf


def test_extract_searchable_pdf_pages():
    pdf_bytes = make_searchable_pdf([
        "SYNTHETIC TENDER DOC: Minimum average annual turnover INR 50 Lakh.",
        "Page 2: Minimum 3 years experience in supplying laboratory servers.",
    ])
    extracted = extract_pdf_pages(
        raw_bytes=pdf_bytes,
        filename="synthetic_tender.pdf",
        max_upload_bytes=5 * 1024 * 1024,
        max_pages=20,
        max_extracted_chars=50_000,
    )
    assert extracted.page_count == 2
    assert "INR 50 Lakh" in extracted.pages[1]
    assert "3 years experience" in extracted.pages[2]


def test_reject_non_pdf_and_bad_magic():
    with pytest.raises(BadRequestError):
        extract_pdf_pages(b"hello", "notes.txt", 1024 * 1024, 10, 10000)

    with pytest.raises(BadRequestError):
        extract_pdf_pages(b"not-a-pdf-header", "fake.pdf", 1024 * 1024, 10, 10000)


def test_reject_oversized_pdf():
    pdf_bytes = make_searchable_pdf(["Valid text on page 1 for size check."])
    with pytest.raises(PayloadTooLargeError):
        extract_pdf_pages(pdf_bytes, "big.pdf", max_upload_bytes=10, max_pages=10, max_extracted_chars=10000)


def test_reject_image_only_scanned_pdf():
    # Valid PDF structure but zero text operators -> triggers scanned/image-only error
    blank_pdf = make_searchable_pdf(["   "])
    with pytest.raises(UnprocessableDocumentError) as exc:
        extract_pdf_pages(blank_pdf, "scanned.pdf", 1024 * 1024, 10, 10000)
    assert "OCR is out of scope" in exc.value.message


def test_evidence_verification_passes_and_catches_hallucinations():
    tender_pdf = extract_pdf_pages(
        make_searchable_pdf(["Bidder must have average annual turnover of Rs. 50 Lakh in last 3 FYs."]),
        "orig.pdf",
        1024 * 1024,
        10,
        10000,
    )

    valid_req = LLMExtractedRequirement(
        requirement_id="REQ-1",
        category=RequirementCategory.FINANCIAL,
        description="Minimum average annual turnover",
        threshold_or_condition="Rs. 50 Lakh",
        numeric_value=50.0,
        currency="INR",
        unit="Lakh",
        mandatory_status=MandatoryStatus.MANDATORY,
        comparison_field=ComparisonField.MIN_ANNUAL_TURNOVER,
        operator=ComparisonOperator.GTE,
        source_document=DocumentKind.ORIGINAL_TENDER,
        page_number=1,
        supporting_quote="average annual turnover of Rs. 50 Lakh in last 3 FYs.",
        confidence=0.95,
    )
    verified = verify_requirement(valid_req, tender_pdf, None)
    assert verified.evidence.quote_verified is True
    assert verified.evidence.numeric_verified is True
    assert verified.manual_review_required is False

    # Wrong page / hallucinated quote -> forced manual review
    bad_req = valid_req.model_copy(update={"page_number": 9, "supporting_quote": "Fabricated clause"})
    flagged = verify_requirement(bad_req, tender_pdf, None)
    assert flagged.evidence.quote_verified is False
    assert flagged.manual_review_required is True


def test_numeric_agreement_checks_lakh_and_crore():
    assert verify_numeric_agreement(50, "Lakh", "Minimum turnover Rs. 50 Lakh") is True
    assert verify_numeric_agreement(5_000_000, "INR", "Minimum turnover Rs. 50 Lakh") is True
    assert verify_numeric_agreement(99, "Lakh", "Minimum turnover Rs. 50 Lakh") is False


def test_amendment_verification_flags_ambiguous():
    tender_pdf = extract_pdf_pages(
        make_searchable_pdf(["Clause 7: Memory shall be 128GB ECC DDR5 with 24 DIMMs leftover."]),
        "orig.pdf",
        1024 * 1024,
        10,
        10000,
    )
    amend_pdf = extract_pdf_pages(
        make_searchable_pdf(["Previous Clause: 24 DIMMs leftover. Amendment Clause: 2 x 64GB modules."]),
        "corr.pdf",
        1024 * 1024,
        10,
        10000,
    )
    ambiguous = LLMExtractedChange(
        change_id="CHG-1",
        change_type=ChangeClassification.AMBIGUOUS,
        summary="Unclear DIMM slot requirement",
        original_quote="24 DIMMs leftover",
        original_page_number=1,
        amended_quote="2 x 64GB modules",
        amendment_page_number=1,
        explanation="Does not state whether expansion slots remain mandatory.",
        potential_impact="Confirm motherboard slot requirement with buyer.",
        confidence=0.6,
        manual_review_required=False,
    )
    verified = verify_amendment_change(ambiguous, tender_pdf, amend_pdf)
    assert verified.amendment_evidence.quote_verified is True
    assert verified.manual_review_required is True


def test_numeric_verification_strict_currency_and_unit_binding():
    # ₹5 lakh against ₹5 lakh -> valid
    assert verify_numeric_agreement(5, "Lakh", "Minimum EMD ₹5 lakh", "INR") is True
    # ₹5 crore against ₹5 crore -> valid
    assert verify_numeric_agreement(5, "Crore", "Turnover ₹5 crore", "INR") is True
    # ₹5 lakh against ₹5 crore -> INVALID
    assert verify_numeric_agreement(5, "Crore", "Minimum EMD ₹5 lakh", "INR") is False
    assert verify_numeric_agreement(5, "Lakh", "Minimum turnover ₹5 crore", "INR") is False
    # ₹50 lakh against ₹5 crore -> INVALID
    assert verify_numeric_agreement(5, "Crore", "Minimum turnover ₹50 lakh", "INR") is False
    # Correct number but wrong currency -> INVALID
    assert verify_numeric_agreement(50, "Lakh", "Fee USD 50", "INR") is False
    assert verify_numeric_agreement(50, "INR", "Fee $50", "INR") is False
    # Multiple unrelated numbers in the same quotation -> matches only bound ₹50 Lakh
    assert verify_numeric_agreement(
        50,
        "Lakh",
        "Clause 12 of Tender 2026: minimum turnover INR 50 Lakh in 3 years.",
        "INR",
    ) is True
    # Missing unit -> invalid (forces manual review)
    assert verify_numeric_agreement(50, None, "Minimum turnover 50", None) is False
    assert verify_numeric_agreement(50, None, "Minimum turnover ₹50 lakh", "INR") is False
    # Ambiguous financial figure without unit -> invalid
    assert verify_numeric_agreement(500000, "INR", "EMD amount 500000", None) is False


def test_ambiguous_multiple_monetary_amounts_require_manual_review():
    # CASE 1: Tiered/conditional amounts -> fail closed (False)
    assert verify_numeric_agreement(
        50,
        "Lakh",
        "Turnover ₹50 lakh for MSE or ₹1 crore for others",
        "INR",
    ) is False

    # CASE 2: Multiple distinct security amounts in same quote -> fail closed (False)
    assert verify_numeric_agreement(
        5,
        "Lakh",
        "EMD ₹5 lakh and Performance Security ₹50 lakh",
        "INR",
    ) is False

    # CASE 3: Equivalent restatement of the exact same amount -> passes (True)
    assert verify_numeric_agreement(
        5,
        "Lakh",
        "EMD ₹5 lakh (Rupees 5 lakh only)",
        "INR",
    ) is True

    # CASE 4: Same numeric amount but different units -> fail closed (False)
    assert verify_numeric_agreement(5, "Crore", "EMD ₹5 lakh", "INR") is False

    # CASE 5: Multiple distinct figures via verify_requirement sets numeric_verified=False & manual_review_required=True
    tender_pdf = extract_pdf_pages(
        make_searchable_pdf(["Turnover Rs. 50 lakh for MSE or Rs. 1 crore for others."]),
        "orig.pdf",
        1024 * 1024,
        10,
        10000,
    )
    req = LLMExtractedRequirement(
        requirement_id="REQ-AMB",
        category=RequirementCategory.FINANCIAL,
        description="Minimum average annual turnover",
        threshold_or_condition="Rs. 50 lakh",
        numeric_value=50.0,
        currency="INR",
        unit="Lakh",
        mandatory_status=MandatoryStatus.MANDATORY,
        comparison_field=ComparisonField.MIN_ANNUAL_TURNOVER,
        operator=ComparisonOperator.GTE,
        source_document=DocumentKind.ORIGINAL_TENDER,
        page_number=1,
        supporting_quote="Turnover Rs. 50 lakh for MSE or Rs. 1 crore for others.",
        confidence=0.9,
    )
    verified = verify_requirement(req, tender_pdf, None)
    assert verified.evidence.quote_verified is True
    assert verified.evidence.numeric_verified is False
    assert verified.manual_review_required is True


def test_numeric_status_not_applicable_and_prefix_percent():
    from app.schemas.tender import NumericVerificationStatus
    from app.services.evidence_verification import verify_numeric_status

    assert verify_numeric_status(None, None, "Bid End Date/Time 28-10-2026") == NumericVerificationStatus.NOT_APPLICABLE
    assert verify_numeric_status(5.0, "%", "ePBG Percentage(%) 5.00") == NumericVerificationStatus.VERIFIED


def test_corrigendum_reproduced_previous_clause_attributed_to_amendment():
    tender_pdf = extract_pdf_pages(
        make_searchable_pdf(["Original bid document without detailed technical spec attachment."]),
        "orig.pdf",
        1024 * 1024,
        10,
        10000,
    )
    amend_pdf = extract_pdf_pages(
        make_searchable_pdf([
            "Previous Clause: 128GB ECC DDR5 RAM. Amendment Clause: 2 x 64GB modules."
        ]),
        "corr.pdf",
        1024 * 1024,
        10,
        10000,
    )
    ch = LLMExtractedChange(
        change_id="CHG-REP",
        change_type=ChangeClassification.TECHNICAL_CHANGED,
        summary="Memory module count updated",
        original_quote="128GB ECC DDR5 RAM.",
        original_clause_source=DocumentKind.AMENDMENT,
        original_page_number=1,
        amended_quote="2 x 64GB modules.",
        amendment_page_number=1,
        explanation="Updated RAM module count.",
        potential_impact="Verify OEM BOM.",
        confidence=0.95,
    )
    verified = verify_amendment_change(ch, tender_pdf, amend_pdf)
    assert verified.original_evidence is not None
    assert verified.original_evidence.document_kind == DocumentKind.AMENDMENT
    assert verified.original_evidence.reproduced_in_amendment is True
    assert verified.original_evidence.quote_verified is True
    assert verified.amendment_evidence.quote_verified is True
