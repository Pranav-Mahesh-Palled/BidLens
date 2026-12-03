import re
from typing import Optional

from app.schemas.tender import (
    AmendmentChange,
    ChangeClassification,
    DocumentKind,
    LLMExtractedChange,
    LLMExtractedRequirement,
    SourceEvidence,
    TenderRequirement,
)
from app.services.pdf_extraction import ExtractedPDF


_LAKH = 100_000.0
_CRORE = 10_000_000.0


def normalize_text(text: str) -> str:
    """Normalize whitespace and common typographic punctuation for conservative quote matching."""
    normalized = (
        text.replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2013", "-")
        .replace("\u2014", "-")
        .replace("\u00a0", " ")
    )
    return re.sub(r"\s+", " ", normalized).strip().lower()


def _extract_quote_numbers(quote: str) -> list[float]:
    """Extract numeric literals from a quote, scaling Indian lakh/crore suffixes when attached."""
    results: list[float] = []
    pattern = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(lakh|lac|lakhs|crore|crores|cr)?", re.I)
    for match in pattern.finditer(quote):
        raw_num = match.group(1).replace(",", "")
        try:
            val = float(raw_num)
        except ValueError:
            continue
        results.append(val)
        suffix = (match.group(2) or "").lower()
        if suffix in ("lakh", "lac", "lakhs"):
            results.append(val * _LAKH)
        elif suffix in ("crore", "crores", "cr"):
            results.append(val * _CRORE)
    return results


def verify_numeric_agreement(
    numeric_value: Optional[float],
    unit: Optional[str],
    quote: str,
) -> bool:
    """Check that an extracted numeric value agrees with numbers present in the supporting quote."""
    if numeric_value is None:
        return True
    if not quote or not quote.strip():
        return False

    candidates = _extract_quote_numbers(quote)
    if not candidates:
        return False

    unit_lower = (unit or "").lower()
    scaled_expected = [numeric_value]
    if "lakh" in unit_lower or "lac" in unit_lower:
        scaled_expected.append(numeric_value * _LAKH)
        scaled_expected.append(numeric_value / _LAKH)
    elif "crore" in unit_lower or unit_lower == "cr":
        scaled_expected.append(numeric_value * _CRORE)
        scaled_expected.append(numeric_value / _CRORE)

    for expected in scaled_expected:
        for candidate in candidates:
            tol = max(1e-3, abs(expected) * 0.01)
            if abs(candidate - expected) <= tol:
                return True
    return False


def verify_quote_on_page(
    pdf: Optional[ExtractedPDF],
    page_number: Optional[int],
    quote: Optional[str],
) -> tuple[bool, Optional[str]]:
    """Verify cited page exists and normalized quote appears on that page."""
    if pdf is None:
        return False, "Referenced document was not provided."
    if page_number is None or page_number < 1 or page_number not in pdf.pages:
        return False, f"Cited page {page_number} does not exist in {pdf.filename} (pages 1-{pdf.page_count})."
    if not quote or len(normalize_text(quote)) < 4:
        return False, "Supporting quotation is missing or too short to verify."

    page_norm = normalize_text(pdf.pages[page_number])
    quote_norm = normalize_text(quote)
    if quote_norm in page_norm:
        return True, None
    return False, f"Supporting quotation could not be matched on page {page_number} of {pdf.filename}."


def verify_requirement(
    raw: LLMExtractedRequirement,
    tender_pdf: ExtractedPDF,
    amendment_pdf: Optional[ExtractedPDF],
) -> TenderRequirement:
    """Validate requirement evidence and force manual review on unverifiable page/quote/numeric claims."""
    target_pdf = tender_pdf if raw.source_document == DocumentKind.ORIGINAL_TENDER else amendment_pdf
    doc_name = target_pdf.filename if target_pdf else f"{raw.source_document.value}.pdf"

    quote_ok, quote_err = verify_quote_on_page(target_pdf, raw.page_number, raw.supporting_quote)
    numeric_ok = verify_numeric_agreement(raw.numeric_value, raw.unit, raw.supporting_quote)

    reasons: list[str] = []
    if raw.review_reason:
        reasons.append(raw.review_reason)
    if not quote_ok and quote_err:
        reasons.append(quote_err)
    if not numeric_ok:
        reasons.append(
            f"Extracted numeric value ({raw.numeric_value} {raw.unit or ''}) could not be confirmed in the supporting quotation."
        )

    manual_review = raw.manual_review_required or (not quote_ok) or (not numeric_ok)
    evidence = SourceEvidence(
        document_kind=raw.source_document,
        filename=doc_name,
        page_number=raw.page_number,
        quote=raw.supporting_quote,
        quote_verified=quote_ok,
        numeric_verified=numeric_ok,
    )
    return TenderRequirement(
        requirement_id=raw.requirement_id,
        category=raw.category,
        description=raw.description,
        threshold_or_condition=raw.threshold_or_condition,
        numeric_value=raw.numeric_value,
        currency=raw.currency,
        unit=raw.unit,
        relevant_period=raw.relevant_period,
        mandatory_status=raw.mandatory_status,
        comparison_field=raw.comparison_field,
        operator=raw.operator,
        evidence=evidence,
        confidence=raw.confidence,
        manual_review_required=manual_review,
        review_reason="; ".join(reasons) if reasons else None,
    )


def verify_amendment_change(
    raw: LLMExtractedChange,
    tender_pdf: ExtractedPDF,
    amendment_pdf: ExtractedPDF,
) -> AmendmentChange:
    """Validate amendment evidence (and optional original evidence) against extracted PDF pages."""
    amend_ok, _ = verify_quote_on_page(amendment_pdf, raw.amendment_page_number, raw.amended_quote)
    amend_evidence = SourceEvidence(
        document_kind=DocumentKind.AMENDMENT,
        filename=amendment_pdf.filename,
        page_number=raw.amendment_page_number,
        quote=raw.amended_quote,
        quote_verified=amend_ok,
        numeric_verified=True,
    )

    orig_evidence: Optional[SourceEvidence] = None
    orig_ok = True
    if raw.original_quote and raw.original_page_number:
        orig_ok, _ = verify_quote_on_page(tender_pdf, raw.original_page_number, raw.original_quote)
        orig_evidence = SourceEvidence(
            document_kind=DocumentKind.ORIGINAL_TENDER,
            filename=tender_pdf.filename,
            page_number=raw.original_page_number,
            quote=raw.original_quote,
            quote_verified=orig_ok,
            numeric_verified=True,
        )

    is_ambiguous = raw.change_type == ChangeClassification.AMBIGUOUS
    manual_review = raw.manual_review_required or is_ambiguous or (not amend_ok) or (not orig_ok)

    return AmendmentChange(
        change_id=raw.change_id,
        change_type=raw.change_type,
        summary=raw.summary,
        linked_requirement_id=raw.linked_requirement_id,
        original_quote=raw.original_quote,
        amended_quote=raw.amended_quote,
        original_evidence=orig_evidence,
        amendment_evidence=amend_evidence,
        explanation=raw.explanation,
        potential_impact=raw.potential_impact,
        confidence=raw.confidence,
        manual_review_required=manual_review,
    )
