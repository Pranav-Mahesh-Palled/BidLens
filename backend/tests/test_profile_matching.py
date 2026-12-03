from app.schemas.tender import (
    CompanyProfile,
    ComparisonField,
    ComparisonOperator,
    DocumentKind,
    MandatoryStatus,
    ReadinessStatus,
    RequirementCategory,
    SourceEvidence,
    SupplierRole,
    TenderRequirement,
    UdyamCategory,
)
from app.services.profile_matching import compare_requirement_with_profile


def _make_req(**overrides) -> TenderRequirement:
    base = dict(
        requirement_id="REQ-1",
        category=RequirementCategory.FINANCIAL,
        description="Minimum average annual turnover of Rs. 50 Lakh",
        threshold_or_condition="Rs. 50 Lakh",
        numeric_value=50.0,
        currency="INR",
        unit="Lakh",
        relevant_period="Last 3 FYs",
        mandatory_status=MandatoryStatus.MANDATORY,
        comparison_field=ComparisonField.MIN_ANNUAL_TURNOVER,
        operator=ComparisonOperator.GTE,
        evidence=SourceEvidence(
            document_kind=DocumentKind.ORIGINAL_TENDER,
            filename="tender.pdf",
            page_number=1,
            quote="Minimum average annual turnover of Rs. 50 Lakh",
            quote_verified=True,
            numeric_verified=True,
        ),
        confidence=0.9,
        manual_review_required=False,
    )
    base.update(overrides)
    return TenderRequirement(**base)


def test_turnover_meets_declared_profile():
    req = _make_req()
    profile = CompanyProfile(
        company_name="Acme Instruments Pvt Ltd",
        supplier_role=SupplierRole.MANUFACTURER,
        annual_turnover_by_fy={
            "2022-23": 5_500_000,
            "2023-24": 6_000_000,
            "2024-25": 7_000_000,
        },
        currency="INR",
    )
    res = compare_requirement_with_profile(req, profile)
    assert res.status == ReadinessStatus.MEETS_DECLARED_PROFILE


def test_turnover_potential_gap():
    req = _make_req()
    profile = CompanyProfile(
        annual_turnover_by_fy={
            "2022-23": 2_000_000,
            "2023-24": 2_500_000,
            "2024-25": 3_000_000,
        },
        currency="INR",
    )
    res = compare_requirement_with_profile(req, profile)
    assert res.status == ReadinessStatus.POTENTIAL_GAP


def test_missing_profile_turnover_is_information_missing():
    req = _make_req()
    profile = CompanyProfile()
    res = compare_requirement_with_profile(req, profile)
    assert res.status == ReadinessStatus.INFORMATION_MISSING


def test_experience_comparison():
    req = _make_req(
        category=RequirementCategory.EXPERIENCE,
        description="Minimum 3 years experience",
        numeric_value=3.0,
        currency=None,
        unit="years",
        comparison_field=ComparisonField.MIN_YEARS_EXPERIENCE,
    )
    assert compare_requirement_with_profile(req, CompanyProfile(years_experience=5)).status == ReadinessStatus.MEETS_DECLARED_PROFILE
    assert compare_requirement_with_profile(req, CompanyProfile(years_experience=1)).status == ReadinessStatus.POTENTIAL_GAP
    assert compare_requirement_with_profile(req, CompanyProfile()).status == ReadinessStatus.INFORMATION_MISSING


def test_udyam_never_auto_decides_emd_exemption_and_flags_trader():
    req = _make_req(
        category=RequirementCategory.EMD_SECURITY,
        description="EMD exemption for eligible MSE manufacturers",
        numeric_value=None,
        currency=None,
        unit=None,
        comparison_field=ComparisonField.UDYAM_REGISTERED,
    )
    trader_profile = CompanyProfile(
        supplier_role=SupplierRole.TRADER,
        udyam_registered=True,
        udyam_category=UdyamCategory.SMALL,
    )
    res = compare_requirement_with_profile(req, trader_profile)
    assert res.status == ReadinessStatus.MANUAL_REVIEW_REQUIRED
    assert any("excluded" in note.lower() for note in res.conditions_to_verify)


def test_turnover_exact_three_year_average():
    req = _make_req(relevant_period="Last 3 FYs")
    profile = CompanyProfile(
        annual_turnover_by_fy={"2022-23": 4_500_000, "2023-24": 5_000_000, "2024-25": 6_000_000},
        currency="INR",
    )
    res = compare_requirement_with_profile(req, profile)
    assert res.status == ReadinessStatus.MEETS_DECLARED_PROFILE


def test_turnover_three_year_period_with_one_missing_year():
    req = _make_req(relevant_period="2022-23, 2023-24, 2024-25")
    profile = CompanyProfile(
        annual_turnover_by_fy={"2022-23": 6_000_000, "2024-25": 7_000_000},
        currency="INR",
    )
    res = compare_requirement_with_profile(req, profile)
    assert res.status == ReadinessStatus.INFORMATION_MISSING
    assert "2023-24" in res.explanation


def test_turnover_two_declared_years_when_three_required():
    req = _make_req(relevant_period="Last 3 FYs")
    profile = CompanyProfile(
        annual_turnover_by_fy={"2023-24": 8_000_000, "2024-25": 9_000_000},
        currency="INR",
    )
    res = compare_requirement_with_profile(req, profile)
    assert res.status == ReadinessStatus.INFORMATION_MISSING


def test_turnover_more_years_declared_uses_only_latest_n():
    # Oldest year 2021-22 is huge (50 Cr), but latest 3 FYs average 30L < 50L -> must NOT pass!
    req = _make_req(relevant_period="Last 3 FYs")
    profile = CompanyProfile(
        annual_turnover_by_fy={
            "2021-22": 500_000_000,
            "2022-23": 3_000_000,
            "2023-24": 3_000_000,
            "2024-25": 3_000_000,
        },
        currency="INR",
    )
    res = compare_requirement_with_profile(req, profile)
    assert res.status == ReadinessStatus.POTENTIAL_GAP


def test_turnover_single_year_requirement():
    req = _make_req(
        description="Minimum annual turnover of Rs. 50 Lakh in FY 2024-25",
        relevant_period="FY 2024-25",
    )
    profile = CompanyProfile(
        annual_turnover_by_fy={"2024-25": 5_500_000},
        currency="INR",
    )
    res = compare_requirement_with_profile(req, profile)
    assert res.status == ReadinessStatus.MEETS_DECLARED_PROFILE


def test_turnover_each_year_vs_average_threshold():
    # Average is 53.3L >= 50L, but 2023-24 is 40L < 50L -> must be POTENTIAL_GAP for "each of"
    req = _make_req(
        description="Minimum annual turnover of Rs. 50 Lakh in each of the last 3 FYs",
        relevant_period="Last 3 FYs",
    )
    profile = CompanyProfile(
        annual_turnover_by_fy={"2022-23": 6_000_000, "2023-24": 4_000_000, "2024-25": 6_000_000},
        currency="INR",
    )
    res = compare_requirement_with_profile(req, profile)
    assert res.status == ReadinessStatus.POTENTIAL_GAP


def test_turnover_invalid_or_negative_values():
    req = _make_req(relevant_period="Last 3 FYs")
    profile = CompanyProfile(
        annual_turnover_by_fy={"2022-23": 6_000_000, "2023-24": -100, "2024-25": 6_000_000},
        currency="INR",
    )
    res = compare_requirement_with_profile(req, profile)
    assert res.status == ReadinessStatus.MANUAL_REVIEW_REQUIRED


def test_turnover_missing_relevant_period():
    req = _make_req(relevant_period=None)
    profile = CompanyProfile(
        annual_turnover_by_fy={"2022-23": 6_000_000, "2023-24": 6_000_000, "2024-25": 6_000_000},
        currency="INR",
    )
    res = compare_requirement_with_profile(req, profile)
    assert res.status == ReadinessStatus.MANUAL_REVIEW_REQUIRED
