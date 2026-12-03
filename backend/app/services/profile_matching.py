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


_LAKH = 100_000.0
_CRORE = 10_000_000.0

_MSE_EXCLUSION_ROLES = {
    SupplierRole.TRADER,
    SupplierRole.DISTRIBUTOR,
    SupplierRole.AUTHORIZED_RESELLER,
}


def normalize_amount_to_inr(value: float, unit: Optional[str], currency: Optional[str]) -> Optional[float]:
    """Convert an extracted INR monetary threshold to raw INR; return None if unit/currency is incompatible."""
    if currency and currency.strip().upper() not in ("INR", "RS", "RS.", "₹", "RUPEES"):
        return None
    u = (unit or "").strip().lower()
    if u in ("", "inr", "rs", "rs.", "rupees"):
        return value
    if "lakh" in u or "lac" in u:
        return value * _LAKH
    if "crore" in u or u == "cr":
        return value * _CRORE
    return None


def _compute_declared_turnover_inr(profile: CompanyProfile) -> tuple[Optional[float], str]:
    if not profile.annual_turnover_by_fy:
        return None, "No annual turnover by financial year declared."
    values = [v for v in profile.annual_turnover_by_fy.values() if v is not None and v >= 0]
    if not values:
        return None, "No valid turnover values declared."
    avg = sum(values) / len(values)
    fys = ", ".join(sorted(profile.annual_turnover_by_fy.keys()))
    return avg, f"Average of declared FYs ({fys}): {profile.currency} {avg:,.0f}"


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

    # 1. Turnover comparison (explicit threshold vs declared turnover)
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
        declared_avg, avg_note = _compute_declared_turnover_inr(profile)
        if declared_avg is None:
            return ProfileComparison(
                requirement_id=req.requirement_id,
                requirement_description=req.description,
                category=req.category,
                status=ReadinessStatus.INFORMATION_MISSING,
                explanation="Tender specifies a turnover threshold, but no annual turnover is declared in Company Profile.",
                profile_field_used="annual_turnover_by_fy",
                conditions_to_verify=["Enter annual turnover by FY (INR) in Company Profile."],
            )
        if declared_avg >= req_inr:
            return ProfileComparison(
                requirement_id=req.requirement_id,
                requirement_description=req.description,
                category=req.category,
                status=ReadinessStatus.MEETS_DECLARED_PROFILE,
                explanation=f"{avg_note} meets or exceeds extracted threshold INR {req_inr:,.0f}.",
                profile_field_used="annual_turnover_by_fy",
                conditions_to_verify=[
                    "Confirm exact FY window (e.g., last 3 FYs) and obtain CA/Statutory Auditor certificate if required."
                ],
            )
        return ProfileComparison(
            requirement_id=req.requirement_id,
            requirement_description=req.description,
            category=req.category,
            status=ReadinessStatus.POTENTIAL_GAP,
            explanation=(
                f"{avg_note} is below extracted threshold INR {req_inr:,.0f}. "
                "Check whether any tender-specific MSE/Startup relaxation applies."
            ),
            profile_field_used="annual_turnover_by_fy",
            conditions_to_verify=[
                "Check Section VIII / Bid Details for any MSE or DPIIT Startup turnover relaxation.",
                "Do not assume relaxation applies unless explicitly permitted in the tender and supported by your role.",
            ],
        )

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

    # 5. Certifications & Documents (exact normalized token match; missing list => INFORMATION_MISSING)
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

    # Default: technical specifications, deadlines, MAF, legal/ambiguous clauses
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
