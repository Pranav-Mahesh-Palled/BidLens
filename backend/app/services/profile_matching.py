from decimal import Decimal, InvalidOperation
import math
import re
from typing import Optional

from app.schemas.tender import (
    ActionItem,
    AmendmentChange,
    ChangeClassification,
    CompanyProfile,
    ComparisonField,
    ProfileComparison,
    ReadinessStatus,
    SupplierRole,
    TenderRequirement,
)


_LAKH = Decimal("100000")
_CRORE = Decimal("10000000")

_MSE_EXCLUSION_ROLES = {
    SupplierRole.TRADER,
    SupplierRole.DISTRIBUTOR,
    SupplierRole.AUTHORIZED_RESELLER,
}


def normalize_amount_to_inr(value: float, unit: Optional[str], currency: Optional[str]) -> Optional[Decimal]:
    """Convert an extracted INR monetary threshold to Decimal INR; return None if unit/currency is incompatible."""
    if currency and currency.strip().upper() not in ("INR", "RS", "RS.", "₹", "RUPEES", "RUPEE"):
        return None
    try:
        dec_val = Decimal(str(value))
    except InvalidOperation:
        return None
    u = (unit or "").strip().lower()
    if u in ("", "inr", "rs", "rs.", "rupees", "rupee"):
        return dec_val
    if "lakh" in u or "lac" in u:
        return dec_val * _LAKH
    if "crore" in u or u == "cr":
        return dec_val * _CRORE
    return None


def _parse_fy_start_year(fy: str) -> Optional[int]:
    """Parse Indian FY strings like '2024-25' or '2024-2025' into start year 2024."""
    m = re.match(r"^\s*(?:fy\s*)?(\d{4})\s*[-/]\s*(\d{2,4})\s*$", fy, re.I)
    if not m:
        return None
    start = int(m.group(1))
    end_raw = m.group(2)
    expected_end_2 = (start + 1) % 100
    expected_end_4 = start + 1
    if len(end_raw) == 2 and int(end_raw) == expected_end_2:
        return start
    if len(end_raw) == 4 and int(end_raw) == expected_end_4:
        return start
    return None


def _detect_turnover_method(req: TenderRequirement) -> str:
    """Identify required turnover basis: 'average', 'each_year', 'any_single_year', or 'unknown'."""
    combined = f"{req.description} {req.threshold_or_condition or ''}".lower()
    if "average" in combined or "avg" in combined:
        return "average"
    if "each of" in combined or "every year" in combined or "all three" in combined or "all 3" in combined:
        return "each_year"
    if "any one" in combined or "any 1" in combined or "at least one" in combined or "single year" in combined:
        return "any_single_year"
    if req.relevant_period and _extract_explicit_fys(req.relevant_period):
        if len(_extract_explicit_fys(req.relevant_period)) == 1:
            return "any_single_year"
    if "annual turnover" in combined:
        return "each_year"
    return "unknown"


def _extract_explicit_fys(period: str) -> list[str]:
    matches = re.findall(r"(20\d{2}\s*[-/]\s*(?:20)?\d{2})", period)
    normalized: list[str] = []
    for raw in matches:
        start = _parse_fy_start_year(raw)
        if start is not None:
            normalized.append(f"{start}-{(start + 1) % 100:02d}")
    return normalized


def _extract_last_n_years(period: str) -> Optional[int]:
    m = re.search(r"(?:last|preceding|past)\s+(\d+|three|two|one|four|five)\s+(?:financial\s+years?|fys?|years?)", period, re.I)
    if not m:
        return None
    word_map = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
    tok = m.group(1).lower()
    return word_map.get(tok) if tok in word_map else int(tok)


def _evaluate_turnover_requirement(
    req: TenderRequirement,
    req_inr: Decimal,
    profile: CompanyProfile,
) -> ProfileComparison:
    """Evaluate declared FY turnovers strictly against the tender's exact period and basis."""
    if not profile.annual_turnover_by_fy:
        return ProfileComparison(
            requirement_id=req.requirement_id,
            requirement_description=req.description,
            category=req.category,
            status=ReadinessStatus.INFORMATION_MISSING,
            explanation="Tender specifies a turnover threshold, but no annual turnover is declared in Company Profile.",
            profile_field_used="annual_turnover_by_fy",
            conditions_to_verify=["Enter annual turnover by financial year (INR) in Company Profile."],
        )

    # Validate all declared turnover entries first (never silently drop negative/invalid numbers)
    parsed_fys: dict[str, tuple[int, Decimal]] = {}
    for fy_label, raw_amt in profile.annual_turnover_by_fy.items():
        if raw_amt is None or isinstance(raw_amt, bool) or not math.isfinite(raw_amt) or raw_amt < 0:
            return ProfileComparison(
                requirement_id=req.requirement_id,
                requirement_description=req.description,
                category=req.category,
                status=ReadinessStatus.MANUAL_REVIEW_REQUIRED,
                explanation=f"Declared turnover for '{fy_label}' is invalid or negative.",
                profile_field_used="annual_turnover_by_fy",
                conditions_to_verify=["Correct negative or invalid financial-year turnover entries."],
            )
        start_yr = _parse_fy_start_year(fy_label)
        if start_yr is None:
            return ProfileComparison(
                requirement_id=req.requirement_id,
                requirement_description=req.description,
                category=req.category,
                status=ReadinessStatus.MANUAL_REVIEW_REQUIRED,
                explanation=f"Financial year label '{fy_label}' is not in standard YYYY-YY format (e.g. 2024-25).",
                profile_field_used="annual_turnover_by_fy",
                conditions_to_verify=["Use standard financial year labels such as 2022-23, 2023-24, 2024-25."],
            )
        canon_label = f"{start_yr}-{(start_yr + 1) % 100:02d}"
        parsed_fys[canon_label] = (start_yr, Decimal(str(raw_amt)))

    period = (req.relevant_period or "").strip()
    if not period:
        return ProfileComparison(
            requirement_id=req.requirement_id,
            requirement_description=req.description,
            category=req.category,
            status=ReadinessStatus.MANUAL_REVIEW_REQUIRED,
            explanation="Tender turnover requirement does not specify the applicable financial-year period.",
            profile_field_used="annual_turnover_by_fy",
            conditions_to_verify=["Verify the exact financial years required in Section VIII / Qualification Criteria."],
        )

    method = _detect_turnover_method(req)
    if method == "unknown":
        return ProfileComparison(
            requirement_id=req.requirement_id,
            requirement_description=req.description,
            category=req.category,
            status=ReadinessStatus.MANUAL_REVIEW_REQUIRED,
            explanation="Could not determine whether the tender requires average turnover, each-year turnover, or single-year turnover.",
            profile_field_used="annual_turnover_by_fy",
            conditions_to_verify=["Check whether threshold applies to 3-year average or individual financial years."],
        )

    explicit_fys = _extract_explicit_fys(period)
    selected_items: list[tuple[str, Decimal]] = []

    if explicit_fys:
        missing = [fy for fy in explicit_fys if fy not in parsed_fys]
        if missing:
            return ProfileComparison(
                requirement_id=req.requirement_id,
                requirement_description=req.description,
                category=req.category,
                status=ReadinessStatus.INFORMATION_MISSING,
                explanation=f"Missing declared turnover for required financial year(s): {', '.join(missing)}.",
                profile_field_used="annual_turnover_by_fy",
                conditions_to_verify=[f"Add declared turnover for {', '.join(missing)} in Company Profile."],
            )
        selected_items = [(fy, parsed_fys[fy][1]) for fy in explicit_fys]
    else:
        n_years = _extract_last_n_years(period)
        if n_years is None or n_years < 1:
            return ProfileComparison(
                requirement_id=req.requirement_id,
                requirement_description=req.description,
                category=req.category,
                status=ReadinessStatus.MANUAL_REVIEW_REQUIRED,
                explanation=f"Applicable turnover period ('{period}') cannot be mapped automatically to exact financial years.",
                profile_field_used="annual_turnover_by_fy",
                conditions_to_verify=["Verify the exact financial-year window in the tender document."],
            )

        if len(parsed_fys) < n_years:
            return ProfileComparison(
                requirement_id=req.requirement_id,
                requirement_description=req.description,
                category=req.category,
                status=ReadinessStatus.INFORMATION_MISSING,
                explanation=(
                    f"Tender requires {n_years} financial year(s) ({period}), but only {len(parsed_fys)} financial year(s) are declared."
                ),
                profile_field_used="annual_turnover_by_fy",
                conditions_to_verify=[f"Declare {n_years} consecutive recent financial years in Company Profile."],
            )

        # Select the most recent N consecutive years; never average non-consecutive / unrelated years
        sorted_by_year = sorted(parsed_fys.items(), key=lambda kv: kv[1][0])
        latest_n = sorted_by_year[-n_years:]
        years_only = [item[1][0] for item in latest_n]
        is_consecutive = all(years_only[i + 1] - years_only[i] == 1 for i in range(len(years_only) - 1))
        if not is_consecutive:
            return ProfileComparison(
                requirement_id=req.requirement_id,
                requirement_description=req.description,
                category=req.category,
                status=ReadinessStatus.MANUAL_REVIEW_REQUIRED,
                explanation=(
                    f"Latest {n_years} declared financial years ({', '.join(k for k, _ in latest_n)}) are not consecutive; "
                    "cannot automatically verify consecutive FY window."
                ),
                profile_field_used="annual_turnover_by_fy",
                conditions_to_verify=["Ensure consecutive financial years are entered without gaps."],
            )
        selected_items = [(k, v[1]) for k, v in latest_n]

    fys_str = ", ".join(k for k, _ in selected_items)
    amounts = [amt for _, amt in selected_items]

    if method == "average":
        metric = sum(amounts, Decimal("0")) / Decimal(len(amounts))
        label = f"Average turnover across {fys_str}: INR {metric:,.0f}"
    elif method == "each_year":
        metric = min(amounts)
        label = f"Minimum annual turnover across {fys_str}: INR {metric:,.0f}"
    else:  # any_single_year
        metric = max(amounts)
        label = f"Highest annual turnover in {fys_str}: INR {metric:,.0f}"

    if metric >= req_inr:
        return ProfileComparison(
            requirement_id=req.requirement_id,
            requirement_description=req.description,
            category=req.category,
            status=ReadinessStatus.MEETS_DECLARED_PROFILE,
            explanation=f"{label} meets or exceeds extracted threshold INR {req_inr:,.0f}.",
            profile_field_used="annual_turnover_by_fy",
            conditions_to_verify=[
                "Verify exact FY cutoff dates in the tender and retain CA/Statutory Auditor turnover certificate."
            ],
        )

    return ProfileComparison(
        requirement_id=req.requirement_id,
        requirement_description=req.description,
        category=req.category,
        status=ReadinessStatus.POTENTIAL_GAP,
        explanation=(
            f"{label} is below extracted threshold INR {req_inr:,.0f}. "
            "BidLens does not infer turnover relaxations from MSE or Startup status."
        ),
        profile_field_used="annual_turnover_by_fy",
        conditions_to_verify=[
            "Check Section VIII / Bid Details for any explicit tender-specific MSE or DPIIT Startup relaxation.",
            "Do not assume relaxation applies unless explicitly permitted in the tender and supported by your supplier role.",
        ],
    )


def compare_requirement_with_profile(
    req: TenderRequirement,
    profile: CompanyProfile,
) -> ProfileComparison:
    """Deterministically compare a verified tender requirement against the declared company profile."""
    if req.manual_review_required or not req.evidence.quote_verified or not req.evidence.numeric_verified:
        return ProfileComparison(
            requirement_id=req.requirement_id,
            requirement_description=req.description,
            category=req.category,
            status=ReadinessStatus.MANUAL_REVIEW_REQUIRED,
            explanation=(
                req.review_reason
                or "Evidence or threshold requires manual verification against the official tender PDF."
            ),
            profile_field_used=None,
            conditions_to_verify=["Inspect the cited page and exact clause in the official tender document."],
        )

    field = req.comparison_field

    # 1. Turnover comparison (strict period + method + Decimal check)
    if field == ComparisonField.MIN_ANNUAL_TURNOVER:
        if req.numeric_value is None:
            return ProfileComparison(
                requirement_id=req.requirement_id,
                requirement_description=req.description,
                category=req.category,
                status=ReadinessStatus.MANUAL_REVIEW_REQUIRED,
                explanation="Turnover condition does not contain a cleanly parseable numeric threshold.",
                profile_field_used="annual_turnover_by_fy",
                conditions_to_verify=["Verify required turnover amount and applicable financial years."],
            )
        req_inr = normalize_amount_to_inr(req.numeric_value, req.unit, req.currency)
        if req_inr is None or profile.currency.upper() != "INR":
            return ProfileComparison(
                requirement_id=req.requirement_id,
                requirement_description=req.description,
                category=req.category,
                status=ReadinessStatus.MANUAL_REVIEW_REQUIRED,
                explanation="Currency or unit mismatch prevents automatic turnover comparison.",
                profile_field_used="annual_turnover_by_fy",
                conditions_to_verify=["Convert turnover figures to a common currency and verify CA certificate."],
            )
        return _evaluate_turnover_requirement(req, req_inr, profile)

    # 2. Years of experience comparison
    if field == ComparisonField.MIN_YEARS_EXPERIENCE:
        if req.numeric_value is None:
            return ProfileComparison(
                requirement_id=req.requirement_id,
                requirement_description=req.description,
                category=req.category,
                status=ReadinessStatus.MANUAL_REVIEW_REQUIRED,
                explanation="Experience clause requires manual review because no clear year count was extracted.",
                profile_field_used="years_experience",
                conditions_to_verify=["Verify required years of manufacturing/supply experience."],
            )
        if profile.years_experience is None:
            return ProfileComparison(
                requirement_id=req.requirement_id,
                requirement_description=req.description,
                category=req.category,
                status=ReadinessStatus.INFORMATION_MISSING,
                explanation="Tender specifies years of experience, but years_experience is missing in Company Profile.",
                profile_field_used="years_experience",
                conditions_to_verify=["Enter years of relevant business experience in Company Profile."],
            )
        if profile.years_experience >= req.numeric_value:
            return ProfileComparison(
                requirement_id=req.requirement_id,
                requirement_description=req.description,
                category=req.category,
                status=ReadinessStatus.MEETS_DECLARED_PROFILE,
                explanation=(
                    f"Declared experience ({profile.years_experience:g} years) meets or exceeds "
                    f"extracted requirement ({req.numeric_value:g} years)."
                ),
                profile_field_used="years_experience",
                conditions_to_verify=["Ensure past experience relates to similar goods and is backed by PO/CRAC copies."],
            )
        return ProfileComparison(
            requirement_id=req.requirement_id,
            requirement_description=req.description,
            category=req.category,
            status=ReadinessStatus.POTENTIAL_GAP,
            explanation=(
                f"Declared experience ({profile.years_experience:g} years) is below "
                f"extracted requirement ({req.numeric_value:g} years)."
            ),
            profile_field_used="years_experience",
            conditions_to_verify=["Check if the tender explicitly grants MSE/Startup experience relaxation."],
        )

    # 3. GST registration presence check
    if field == ComparisonField.GST_REGISTERED:
        if profile.gst_registered is None:
            return ProfileComparison(
                requirement_id=req.requirement_id,
                requirement_description=req.description,
                category=req.category,
                status=ReadinessStatus.INFORMATION_MISSING,
                explanation="Tender references GST registration, but GST status is not declared in Company Profile.",
                profile_field_used="gst_registered",
                conditions_to_verify=["Select GST registration status in Company Profile."],
            )
        if profile.gst_registered:
            return ProfileComparison(
                requirement_id=req.requirement_id,
                requirement_description=req.description,
                category=req.category,
                status=ReadinessStatus.MEETS_DECLARED_PROFILE,
                explanation="Declared GST registration is available (self-declared).",
                profile_field_used="gst_registered",
                conditions_to_verify=["Verify active GSTIN and matching HSN/SAC classification."],
            )
        return ProfileComparison(
            requirement_id=req.requirement_id,
            requirement_description=req.description,
            category=req.category,
            status=ReadinessStatus.POTENTIAL_GAP,
            explanation="Declared GST registration is marked No, while the tender references GST.",
            profile_field_used="gst_registered",
            conditions_to_verify=["Confirm whether GST registration is mandatory for this procurement."],
        )

    # 4. Udyam / MSE & DPIIT Startup: NEVER auto-decide exemption or eligibility
    if field in (ComparisonField.UDYAM_REGISTERED, ComparisonField.DPIIT_STARTUP):
        notes = [
            "Udyam registration alone does not establish EMD exemption or MSE purchase preference.",
            "Under the applicable MSE Procurement Policy, traders, distributors, sole agents, and works contracts are generally excluded from MSE benefits in goods procurement.",
            "Verify the actual tender clause, supplier role, and applicable GFR/portal rules.",
        ]
        if profile.supplier_role in _MSE_EXCLUSION_ROLES and profile.udyam_registered:
            notes.insert(
                0,
                f"Declared supplier role is '{profile.supplier_role.value}', which is typically excluded from MSE goods benefits.",
            )
        return ProfileComparison(
            requirement_id=req.requirement_id,
            requirement_description=req.description,
            category=req.category,
            status=ReadinessStatus.MANUAL_REVIEW_REQUIRED,
            explanation=(
                "MSE/Startup relaxations and EMD exemptions cannot be automatically decided and require human verification "
                "against the tender wording and applicable procurement policy."
            ),
            profile_field_used="udyam_registered" if field == ComparisonField.UDYAM_REGISTERED else "dpiit_startup",
            conditions_to_verify=notes,
        )

    # 5. Certifications & Documents
    if field == ComparisonField.CERTIFICATION:
        if not profile.certifications:
            return ProfileComparison(
                requirement_id=req.requirement_id,
                requirement_description=req.description,
                category=req.category,
                status=ReadinessStatus.INFORMATION_MISSING,
                explanation="No certifications are listed in Company Profile to check against this requirement.",
                profile_field_used="certifications",
                conditions_to_verify=["Add held certifications (e.g., ISO 9001, BIS) or verify manually."],
            )
        target = (req.threshold_or_condition or req.description).lower()
        matched = [c for c in profile.certifications if c.strip().lower() in target]
        if matched:
            return ProfileComparison(
                requirement_id=req.requirement_id,
                requirement_description=req.description,
                category=req.category,
                status=ReadinessStatus.MANUAL_REVIEW_REQUIRED,
                explanation=(
                    f"Declared certification ({', '.join(matched)}) appears related, but certificate validity, "
                    "scope, and issuing authority must be verified manually."
                ),
                profile_field_used="certifications",
                conditions_to_verify=["Verify certificate expiry date and exact standard/grade required by the tender."],
            )
        return ProfileComparison(
            requirement_id=req.requirement_id,
            requirement_description=req.description,
            category=req.category,
            status=ReadinessStatus.POTENTIAL_GAP,
            explanation="Declared certifications do not list a match for this requirement.",
            profile_field_used="certifications",
            conditions_to_verify=["Confirm whether this certification is mandatory or optional."],
        )

    if field == ComparisonField.DOCUMENT:
        if not profile.available_documents:
            return ProfileComparison(
                requirement_id=req.requirement_id,
                requirement_description=req.description,
                category=req.category,
                status=ReadinessStatus.INFORMATION_MISSING,
                explanation="No available tender documents are listed in Company Profile.",
                profile_field_used="available_documents",
                conditions_to_verify=["Prepare and verify all required forms/certificates listed in the tender."],
            )
        target = (req.threshold_or_condition or req.description).lower()
        matched = [d for d in profile.available_documents if d.strip().lower() in target]
        if matched:
            return ProfileComparison(
                requirement_id=req.requirement_id,
                requirement_description=req.description,
                category=req.category,
                status=ReadinessStatus.MANUAL_REVIEW_REQUIRED,
                explanation=(
                    f"Declared document ({', '.join(matched)}) is listed, but tender-specific wording "
                    "(e.g., tender-specific MAF or notarized/CA format) must be checked manually."
                ),
                profile_field_used="available_documents",
                conditions_to_verify=["Confirm document format, dates, and tender reference number match."],
            )
        return ProfileComparison(
            requirement_id=req.requirement_id,
            requirement_description=req.description,
            category=req.category,
            status=ReadinessStatus.MANUAL_REVIEW_REQUIRED,
            explanation="Required tender document availability must be confirmed manually against submission annexures.",
            profile_field_used="available_documents",
            conditions_to_verify=["Review Section I/VIII/ATC document checklist in the official tender."],
        )

    return ProfileComparison(
        requirement_id=req.requirement_id,
        requirement_description=req.description,
        category=req.category,
        status=ReadinessStatus.MANUAL_REVIEW_REQUIRED,
        explanation="This requirement involves technical, procedural, or legal terms that require human verification.",
        profile_field_used=None,
        conditions_to_verify=["Review the cited quotation and page directly before bid preparation."],
    )


def build_action_checklist(
    comparisons: list[ProfileComparison],
    changes: list[AmendmentChange],
) -> list[ActionItem]:
    """Generate a prioritized, non-binding action checklist from readiness comparisons and corrigendum changes."""
    actions: list[ActionItem] = []
    idx = 1

    for ch in changes:
        if ch.change_type in (
            ChangeClassification.DEADLINE_CHANGED,
            ChangeClassification.SECURITY_CHANGED,
            ChangeClassification.TECHNICAL_CHANGED,
            ChangeClassification.EXPERIENCE_CHANGED,
            ChangeClassification.AMBIGUOUS,
            ChangeClassification.ADDED,
        ) or ch.manual_review_required:
            actions.append(
                ActionItem(
                    action_id=f"ACT-{idx}",
                    priority="HIGH" if ch.change_type != ChangeClassification.CLARIFICATION else "MEDIUM",
                    title=f"Review corrigendum {ch.change_type.value}: {ch.summary[:80]}",
                    detail=ch.potential_impact,
                    related_id=ch.change_id,
                )
            )
            idx += 1

    for comp in comparisons:
        if comp.status == ReadinessStatus.POTENTIAL_GAP:
            actions.append(
                ActionItem(
                    action_id=f"ACT-{idx}",
                    priority="HIGH",
                    title=f"Address potential gap: {comp.requirement_description[:80]}",
                    detail=comp.explanation,
                    related_id=comp.requirement_id,
                )
            )
            idx += 1
        elif comp.status == ReadinessStatus.INFORMATION_MISSING:
            actions.append(
                ActionItem(
                    action_id=f"ACT-{idx}",
                    priority="MEDIUM",
                    title=f"Complete profile detail: {comp.requirement_description[:80]}",
                    detail=comp.explanation,
                    related_id=comp.requirement_id,
                )
            )
            idx += 1
        elif comp.status == ReadinessStatus.MANUAL_REVIEW_REQUIRED:
            actions.append(
                ActionItem(
                    action_id=f"ACT-{idx}",
                    priority="MEDIUM",
                    title=f"Verify manually: {comp.requirement_description[:80]}",
                    detail=comp.conditions_to_verify[0] if comp.conditions_to_verify else comp.explanation,
                    related_id=comp.requirement_id,
                )
            )
            idx += 1

    return actions
