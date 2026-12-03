from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import re
from typing import Optional

from app.schemas.tender import (
    AmendmentChange,
    ChangeClassification,
    DocumentKind,
    LLMExtractedChange,
    LLMExtractedRequirement,
    NumericVerificationStatus,
    SourceEvidence,
    TenderRequirement,
)
from app.services.pdf_extraction import ExtractedPDF, conservative_normalize_text


_LAKH = Decimal("100000")
_CRORE = Decimal("10000000")

_CURRENCY_MAP = {
    "₹": "INR",
    "rs": "INR",
    "rs.": "INR",
    "inr": "INR",
    "rupees": "INR",
    "rupee": "INR",
    "$": "USD",
    "usd": "USD",
    "€": "EUR",
    "eur": "EUR",
    "£": "GBP",
    "gbp": "GBP",
}

_MONETARY_SCALES = {
    "lakh": _LAKH,
    "lac": _LAKH,
    "lakhs": _LAKH,
    "lacs": _LAKH,
    "crore": _CRORE,
    "crores": _CRORE,
    "cr": _CRORE,
}

_NON_MONETARY_UNIT_FAMILIES = {
    "year": "years",
    "years": "years",
    "yr": "years",
    "yrs": "years",
    "month": "months",
    "months": "months",
    "day": "days",
    "days": "days",
    "%": "percent",
    "(%)": "percent",
    "percent": "percent",
    "pct": "percent",
}


@dataclass(frozen=True)
class BoundNumericMention:
    raw_value: Decimal
    currency: Optional[str]
    scale_unit: Optional[str]
    non_monetary_unit: Optional[str]
    normalized_inr: Optional[Decimal]


def normalize_text(text: str) -> str:
    """Normalize whitespace, Unicode NFC, soft hyphens, and punctuation for conservative quote matching."""
    return conservative_normalize_text(text).lower()


def _canon_currency(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    cleaned = raw.strip().lower()
    return _CURRENCY_MAP.get(cleaned, raw.strip().upper())


def _extract_bound_mentions(quote: str) -> list[BoundNumericMention]:
    """Extract numeric mentions bound strictly to their immediate currency and unit tokens."""
    pattern = re.compile(
        r"(?:(?P<pre_cur>₹|rs\.?|inr|usd|\$|eur|€|gbp|£)\s*)?"
        r"(?:(?P<pre_unit>\(%\)|%)\s*)?"
        r"(?P<num>\d[\d,]*(?:\.\d+)?)"
        r"(?:\s*(?P<unit>lakhs?|lacs?|crores?|cr|years?|yrs?|months?|days?|\(%\)|%|percent))?"
        r"(?:\s*(?P<post_cur>inr|rs\.?|rupees?|usd|eur|gbp))?",
        re.I,
    )
    mentions: list[BoundNumericMention] = []
    for m in pattern.finditer(quote):
        raw_num = m.group("num").replace(",", "")
        try:
            dec_val = Decimal(raw_num)
        except InvalidOperation:
            continue

        cur = _canon_currency(m.group("pre_cur") or m.group("post_cur"))
        unit_tok = (m.group("unit") or m.group("pre_unit") or "").strip().lower()

        scale_unit: Optional[str] = None
        non_mon_unit: Optional[str] = None
        norm_inr: Optional[Decimal] = None

        if unit_tok in _MONETARY_SCALES:
            scale_unit = "lakh" if unit_tok.startswith("la") else "crore"
            if cur is None or cur == "INR":
                norm_inr = dec_val * _MONETARY_SCALES[unit_tok]
                cur = cur or "INR"
        elif unit_tok in _NON_MONETARY_UNIT_FAMILIES:
            non_mon_unit = _NON_MONETARY_UNIT_FAMILIES[unit_tok]
        elif cur == "INR":
            norm_inr = dec_val

        mentions.append(
            BoundNumericMention(
                raw_value=dec_val,
                currency=cur,
                scale_unit=scale_unit,
                non_monetary_unit=non_mon_unit,
                normalized_inr=norm_inr,
            )
        )
    return mentions


def _to_decimal_inr(value: Decimal, unit: Optional[str], currency: Optional[str]) -> tuple[Optional[Decimal], bool]:
    """Convert extracted value+unit+currency to canonical INR Decimal; returns (amount, is_monetary_with_unit)."""
    canon_cur = _canon_currency(currency)
    u = (unit or "").strip().lower()

    if canon_cur and canon_cur != "INR":
        return None, True

    if u in _MONETARY_SCALES:
        return value * _MONETARY_SCALES[u], True

    if u in ("inr", "rs", "rs.", "rupees", "rupee"):
        return value, True

    if canon_cur == "INR" and not u:
        return value, False

    return None, False


def verify_numeric_status(
    numeric_value: Optional[float],
    unit: Optional[str],
    quote: str,
    currency: Optional[str] = None,
) -> NumericVerificationStatus:
    """Strictly verify extracted numeric value, unit, and currency against the supporting quotation."""
    if numeric_value is None:
        return NumericVerificationStatus.NOT_APPLICABLE
    if not quote or not quote.strip():
        return NumericVerificationStatus.FAILED

    try:
        expected_dec = Decimal(str(numeric_value))
    except InvalidOperation:
        return NumericVerificationStatus.FAILED

    mentions = _extract_bound_mentions(quote)
    if not mentions:
        return NumericVerificationStatus.FAILED

    canon_cur = _canon_currency(currency)
    u = (unit or "").strip().lower()

    # Case 1: Monetary / Indian scale comparison (Lakh, Crore, INR)
    expected_inr, has_explicit_monetary_unit = _to_decimal_inr(expected_dec, unit, currency)
    if expected_inr is not None or canon_cur is not None or u in _MONETARY_SCALES:
        if canon_cur and canon_cur != "INR":
            distinct_foreign: set[tuple[str, Decimal]] = set()
            matched_foreign = 0
            for m in mentions:
                if m.currency or m.normalized_inr is not None:
                    cur_key = m.currency or "INR"
                    amt_key = m.normalized_inr if (cur_key == "INR" and m.normalized_inr is not None) else m.raw_value
                    distinct_foreign.add((cur_key, amt_key))
                if m.currency == canon_cur and abs(m.raw_value - expected_dec) <= Decimal("0.01"):
                    matched_foreign += 1
            if len(distinct_foreign) > 1:
                return NumericVerificationStatus.MANUAL_REVIEW_REQUIRED
            return NumericVerificationStatus.VERIFIED if matched_foreign > 0 else NumericVerificationStatus.FAILED

        if expected_inr is None:
            return NumericVerificationStatus.FAILED

        matched_mentions = 0
        distinct_inr_amounts: set[Decimal] = set()
        has_foreign_currency = False
        for m in mentions:
            if m.currency and m.currency != "INR":
                has_foreign_currency = True
                continue
            if m.normalized_inr is not None:
                distinct_inr_amounts.add(m.normalized_inr.normalize())
                tol = max(Decimal("0.01"), expected_inr * Decimal("0.001"))
                if abs(m.normalized_inr - expected_inr) <= tol:
                    if not has_explicit_monetary_unit and m.scale_unit is not None:
                        continue
                    matched_mentions += 1

        if has_foreign_currency:
            return NumericVerificationStatus.FAILED
        if len(distinct_inr_amounts) > 1:
            return NumericVerificationStatus.MANUAL_REVIEW_REQUIRED
        if matched_mentions > 0:
            return NumericVerificationStatus.VERIFIED
        # If quote has bare number without currency/unit when monetary INR was claimed -> manual review
        if not distinct_inr_amounts and any(abs(m.raw_value - expected_dec) <= Decimal("0.01") for m in mentions):
            return NumericVerificationStatus.MANUAL_REVIEW_REQUIRED
        return NumericVerificationStatus.FAILED

    # Case 2: Non-monetary unit (years, months, days, %)
    if u in _NON_MONETARY_UNIT_FAMILIES:
        expected_family = _NON_MONETARY_UNIT_FAMILIES[u]
        for m in mentions:
            if m.non_monetary_unit == expected_family and abs(m.raw_value - expected_dec) <= Decimal("0.01"):
                return NumericVerificationStatus.VERIFIED
        return NumericVerificationStatus.FAILED

    # Case 3: Unit omitted completely -> unsafe to auto-verify numeric claims without unit context
    return NumericVerificationStatus.MANUAL_REVIEW_REQUIRED


def verify_numeric_agreement(
    numeric_value: Optional[float],
    unit: Optional[str],
    quote: str,
    currency: Optional[str] = None,
) -> bool:
    """Boolean helper preserved for callers: True when numeric check is VERIFIED or NOT_APPLICABLE."""
    status = verify_numeric_status(numeric_value, unit, quote, currency)
    return status in (NumericVerificationStatus.VERIFIED, NumericVerificationStatus.NOT_APPLICABLE)


def verify_quote_on_page(
    pdf: Optional[ExtractedPDF],
    page_number: Optional[int],
    quote: Optional[str],
) -> tuple[bool, Optional[str]]:
    """Verify cited page exists and conservatively normalized quote appears on that page."""
    if pdf is None:
        return False, "Referenced document was not provided."
    if page_number is None or page_number < 1 or page_number not in pdf.pages:
        return False, f"Cited page {page_number} does not exist in {pdf.filename} (pages 1-{pdf.page_count})."
    if not quote or len(normalize_text(quote)) < 4:
        return False, "Supporting quotation is missing or too short to verify."

    raw_norm = pdf.normalized_pages.get(page_number) or conservative_normalize_text(pdf.pages[page_number])
    page_norm = raw_norm.lower()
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
    num_status = verify_numeric_status(raw.numeric_value, raw.unit, raw.supporting_quote, raw.currency)
    numeric_ok = num_status in (NumericVerificationStatus.VERIFIED, NumericVerificationStatus.NOT_APPLICABLE)

    reasons: list[str] = []
    if raw.review_reason:
        reasons.append(raw.review_reason)
    if not quote_ok and quote_err:
        reasons.append(quote_err)
    if not numeric_ok:
        reasons.append(
            f"Numeric check status '{num_status.value}' for ({raw.numeric_value} {raw.currency or ''} {raw.unit or ''})."
        )

    manual_review = raw.manual_review_required or (not quote_ok) or (not numeric_ok)
    evidence = SourceEvidence(
        document_kind=raw.source_document,
        filename=doc_name,
        page_number=raw.page_number,
        quote=raw.supporting_quote,
        quote_verified=quote_ok,
        numeric_verified=numeric_ok,
        numeric_status=num_status,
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
    """Validate amendment evidence and previous-clause source attribution without misattributing reproduced clauses."""
    amend_ok, _ = verify_quote_on_page(amendment_pdf, raw.amendment_page_number, raw.amended_quote)
    amend_evidence = SourceEvidence(
        document_kind=DocumentKind.AMENDMENT,
        filename=amendment_pdf.filename,
        page_number=raw.amendment_page_number,
        quote=raw.amended_quote,
        quote_verified=amend_ok,
        numeric_verified=True,
        numeric_status=NumericVerificationStatus.NOT_APPLICABLE,
    )

    orig_evidence: Optional[SourceEvidence] = None
    orig_ok = True
    if raw.original_quote:
        reproduced = raw.original_clause_source == DocumentKind.AMENDMENT
        if reproduced:
            orig_page = raw.original_page_number or raw.amendment_page_number
            orig_ok, _ = verify_quote_on_page(amendment_pdf, orig_page, raw.original_quote)
            orig_evidence = SourceEvidence(
                document_kind=DocumentKind.AMENDMENT,
                filename=amendment_pdf.filename,
                page_number=orig_page,
                quote=raw.original_quote,
                quote_verified=orig_ok,
                numeric_verified=True,
                numeric_status=NumericVerificationStatus.NOT_APPLICABLE,
                reproduced_in_amendment=True,
            )
        elif raw.original_page_number:
            orig_ok, _ = verify_quote_on_page(tender_pdf, raw.original_page_number, raw.original_quote)
            orig_evidence = SourceEvidence(
                document_kind=DocumentKind.ORIGINAL_TENDER,
                filename=tender_pdf.filename,
                page_number=raw.original_page_number,
                quote=raw.original_quote,
                quote_verified=orig_ok,
                numeric_verified=True,
                numeric_status=NumericVerificationStatus.NOT_APPLICABLE,
                reproduced_in_amendment=False,
            )
        else:
            orig_ok = False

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
