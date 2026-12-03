from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class SupplierRole(str, Enum):
    MANUFACTURER = "manufacturer"
    TRADER = "trader"
    DISTRIBUTOR = "distributor"
    AUTHORIZED_RESELLER = "authorized_reseller"
    OTHER = "other"


class UdyamCategory(str, Enum):
    MICRO = "micro"
    SMALL = "small"
    MEDIUM = "medium"
    NOT_APPLICABLE = "not_applicable"


class DocumentKind(str, Enum):
    ORIGINAL_TENDER = "original_tender"
    AMENDMENT = "amendment"


class RequirementCategory(str, Enum):
    ELIGIBILITY = "eligibility"
    FINANCIAL = "financial"
    EXPERIENCE = "experience"
    TECHNICAL = "technical"
    DEADLINE = "deadline"
    EMD_SECURITY = "emd_security"
    PERFORMANCE_SECURITY = "performance_security"
    DOCUMENTATION = "documentation"
    OTHER = "other"


class MandatoryStatus(str, Enum):
    MANDATORY = "mandatory"
    CONDITIONAL = "conditional"
    UNCERTAIN = "uncertain"


class ComparisonField(str, Enum):
    MIN_ANNUAL_TURNOVER = "min_annual_turnover"
    MIN_YEARS_EXPERIENCE = "min_years_experience"
    GST_REGISTERED = "gst_registered"
    UDYAM_REGISTERED = "udyam_registered"
    DPIIT_STARTUP = "dpiit_startup"
    CERTIFICATION = "certification"
    DOCUMENT = "document"
    NONE = "none"


class ComparisonOperator(str, Enum):
    GTE = "gte"
    GT = "gt"
    EQ = "eq"
    CONTAINS = "contains"
    MANUAL_REVIEW = "manual_review"


class ChangeClassification(str, Enum):
    ADDED = "ADDED"
    MODIFIED = "MODIFIED"
    REMOVED = "REMOVED"
    CLARIFICATION = "CLARIFICATION"
    DEADLINE_CHANGED = "DEADLINE_CHANGED"
    SECURITY_CHANGED = "SECURITY_CHANGED"
    TECHNICAL_CHANGED = "TECHNICAL_CHANGED"
    EXPERIENCE_CHANGED = "EXPERIENCE_CHANGED"
    AMBIGUOUS = "AMBIGUOUS"


class ReadinessStatus(str, Enum):
    MEETS_DECLARED_PROFILE = "MEETS_DECLARED_PROFILE"
    POTENTIAL_GAP = "POTENTIAL_GAP"
    INFORMATION_MISSING = "INFORMATION_MISSING"
    MANUAL_REVIEW_REQUIRED = "MANUAL_REVIEW_REQUIRED"


class CompanyProfile(BaseModel):
    company_name: Optional[str] = None
    supplier_role: SupplierRole = SupplierRole.OTHER
    business_type: Optional[str] = None
    product_categories: list[str] = Field(default_factory=list)
    annual_turnover_by_fy: dict[str, float] = Field(default_factory=dict)
    currency: str = "INR"
    years_experience: Optional[float] = Field(default=None, ge=0)
    gst_registered: Optional[bool] = None
    udyam_registered: Optional[bool] = None
    udyam_category: UdyamCategory = UdyamCategory.NOT_APPLICABLE
    dpiit_startup: Optional[bool] = None
    other_registrations: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    available_documents: list[str] = Field(default_factory=list)
    self_declared_notes: Optional[str] = None
    is_self_declared: bool = True


class NumericVerificationStatus(str, Enum):
    VERIFIED = "VERIFIED"
    FAILED = "FAILED"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    MANUAL_REVIEW_REQUIRED = "MANUAL_REVIEW_REQUIRED"


class SourceEvidence(BaseModel):
    document_kind: DocumentKind
    filename: str
    page_number: int = Field(..., ge=1)
    quote: str
    quote_verified: bool = False
    numeric_verified: bool = True
    numeric_status: NumericVerificationStatus = NumericVerificationStatus.NOT_APPLICABLE
    reproduced_in_amendment: bool = False


class TenderMetadata(BaseModel):
    tender_reference: Optional[str] = None
    tender_title: Optional[str] = None
    procuring_entity: Optional[str] = None
    submission_deadline: Optional[str] = None
    deadline_extension_type: Optional[str] = None
    emd_summary: Optional[str] = None
    performance_security_summary: Optional[str] = None


class LLMExtractedRequirement(BaseModel):
    requirement_id: str
    category: RequirementCategory
    description: str
    threshold_or_condition: Optional[str] = None
    numeric_value: Optional[float] = None
    currency: Optional[str] = None
    unit: Optional[str] = None
    relevant_period: Optional[str] = None
    mandatory_status: MandatoryStatus = MandatoryStatus.MANDATORY
    comparison_field: ComparisonField = ComparisonField.NONE
    operator: ComparisonOperator = ComparisonOperator.MANUAL_REVIEW
    source_document: DocumentKind = DocumentKind.ORIGINAL_TENDER
    page_number: int = Field(..., ge=1)
    supporting_quote: str
    confidence: float = Field(default=0.7, ge=0.0, le=1.0)
    manual_review_required: bool = False
    review_reason: Optional[str] = None


class LLMExtractedChange(BaseModel):
    change_id: str
    change_type: ChangeClassification
    summary: str
    linked_requirement_id: Optional[str] = None
    original_quote: Optional[str] = None
    original_clause_source: Optional[DocumentKind] = None
    original_page_number: Optional[int] = Field(default=None, ge=1)
    amended_quote: str
    amendment_page_number: int = Field(..., ge=1)
    explanation: str
    potential_impact: str
    confidence: float = Field(default=0.7, ge=0.0, le=1.0)
    manual_review_required: bool = False


class LLMExtractionResult(BaseModel):
    tender_metadata: TenderMetadata = Field(default_factory=TenderMetadata)
    requirements: list[LLMExtractedRequirement] = Field(default_factory=list)
    amendment_changes: list[LLMExtractedChange] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class TenderRequirement(BaseModel):
    requirement_id: str
    category: RequirementCategory
    description: str
    threshold_or_condition: Optional[str] = None
    numeric_value: Optional[float] = None
    currency: Optional[str] = None
    unit: Optional[str] = None
    relevant_period: Optional[str] = None
    mandatory_status: MandatoryStatus
    comparison_field: ComparisonField
    operator: ComparisonOperator
    evidence: SourceEvidence
    confidence: float = Field(..., ge=0.0, le=1.0)
    manual_review_required: bool
    review_reason: Optional[str] = None


class AmendmentChange(BaseModel):
    change_id: str
    change_type: ChangeClassification
    summary: str
    linked_requirement_id: Optional[str] = None
    original_quote: Optional[str] = None
    amended_quote: Optional[str] = None
    original_evidence: Optional[SourceEvidence] = None
    amendment_evidence: SourceEvidence
    explanation: str
    potential_impact: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    manual_review_required: bool


class ProfileComparison(BaseModel):
    requirement_id: str
    requirement_description: str
    category: RequirementCategory
    status: ReadinessStatus
    explanation: str
    profile_field_used: Optional[str] = None
    conditions_to_verify: list[str] = Field(default_factory=list)


class ActionItem(BaseModel):
    action_id: str
    priority: str
    title: str
    detail: str
    related_id: Optional[str] = None


class EvidenceSummary(BaseModel):
    total_requirements: int
    verified_requirements: int
    unverified_requirements: int
    numeric_applicable_requirements: int = 0
    numeric_verified_requirements: int = 0
    total_changes: int
    verified_changes: int


class AnalysisResponse(BaseModel):
    analysis_id: str
    model_used: str
    is_synthetic_demo: bool = False
    tender_metadata: TenderMetadata
    requirements: list[TenderRequirement]
    amendment_changes: list[AmendmentChange]
    profile_comparisons: list[ProfileComparison]
    action_checklist: list[ActionItem]
    evidence_summary: EvidenceSummary
    warnings: list[str] = Field(default_factory=list)
    disclaimer: str = (
        "Informational readiness support only. BidLens does not determine legal eligibility "
        "or guarantee bid acceptance. Always verify all requirements and corrigenda directly "
        "against the official tender documents and applicable procurement rules."
    )


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    configured_model: str
    gemini_configured: bool
    max_upload_mb: int
    max_total_pages: int
