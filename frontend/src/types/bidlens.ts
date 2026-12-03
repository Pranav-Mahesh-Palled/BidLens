export type SupplierRole =
  | "manufacturer"
  | "trader"
  | "distributor"
  | "authorized_reseller"
  | "other";

export type UdyamCategory = "micro" | "small" | "medium" | "not_applicable";

export type ChangeClassification =
  | "ADDED"
  | "MODIFIED"
  | "REMOVED"
  | "CLARIFICATION"
  | "DEADLINE_CHANGED"
  | "SECURITY_CHANGED"
  | "TECHNICAL_CHANGED"
  | "EXPERIENCE_CHANGED"
  | "AMBIGUOUS";

export type ReadinessStatus =
  | "MEETS_DECLARED_PROFILE"
  | "POTENTIAL_GAP"
  | "INFORMATION_MISSING"
  | "MANUAL_REVIEW_REQUIRED";

export interface CompanyProfile {
  company_name: string | null;
  supplier_role: SupplierRole;
  business_type: string | null;
  product_categories: string[];
  annual_turnover_by_fy: Record<string, number>;
  currency: string;
  years_experience: number | null;
  gst_registered: boolean | null;
  udyam_registered: boolean | null;
  udyam_category: UdyamCategory;
  dpiit_startup: boolean | null;
  other_registrations: string[];
  certifications: string[];
  available_documents: string[];
  self_declared_notes: string | null;
  is_self_declared: boolean;
}

export interface SourceEvidence {
  document_kind: "original_tender" | "amendment";
  filename: string;
  page_number: number;
  quote: string;
  quote_verified: boolean;
  numeric_verified: boolean;
}

export interface TenderMetadata {
  tender_reference: string | null;
  tender_title: string | null;
  procuring_entity: string | null;
  submission_deadline: string | null;
  deadline_extension_type: string | null;
  emd_summary: string | null;
  performance_security_summary: string | null;
}

export interface TenderRequirement {
  requirement_id: string;
  category: string;
  description: string;
  threshold_or_condition: string | null;
  numeric_value: number | null;
  currency: string | null;
  unit: string | null;
  relevant_period: string | null;
  mandatory_status: "mandatory" | "conditional" | "uncertain";
  comparison_field: string;
  operator: string;
  evidence: SourceEvidence;
  confidence: number;
  manual_review_required: boolean;
  review_reason: string | null;
}

export interface AmendmentChange {
  change_id: string;
  change_type: ChangeClassification;
  summary: string;
  linked_requirement_id: string | null;
  original_quote: string | null;
  amended_quote: string | null;
  original_evidence: SourceEvidence | null;
  amendment_evidence: SourceEvidence;
  explanation: string;
  potential_impact: string;
  confidence: number;
  manual_review_required: boolean;
}

export interface ProfileComparison {
  requirement_id: string;
  requirement_description: string;
  category: string;
  status: ReadinessStatus;
  explanation: string;
  profile_field_used: string | null;
  conditions_to_verify: string[];
}

export interface ActionItem {
  action_id: string;
  priority: string;
  title: string;
  detail: string;
  related_id: string | null;
}

export interface EvidenceSummary {
  total_requirements: number;
  verified_requirements: number;
  unverified_requirements: number;
  total_changes: number;
  verified_changes: number;
}

export interface AnalysisResponse {
  analysis_id: string;
  model_used: string;
  is_synthetic_demo: boolean;
  tender_metadata: TenderMetadata;
  requirements: TenderRequirement[];
  amendment_changes: AmendmentChange[];
  profile_comparisons: ProfileComparison[];
  action_checklist: ActionItem[];
  evidence_summary: EvidenceSummary;
  warnings: string[];
  disclaimer: string;
}

export interface HealthResponse {
  status: string;
  app_name: string;
  version: string;
  configured_model: string;
  gemini_configured: boolean;
  max_upload_mb: number;
  max_total_pages: number;
}
