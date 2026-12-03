import { CompanyProfile } from "../types/bidlens";

export const PROFILE_STORAGE_KEY = "bidlens_company_profile_v1";

export const DEFAULT_COMPANY_PROFILE: CompanyProfile = {
  company_name: "",
  supplier_role: "manufacturer",
  business_type: "",
  product_categories: [],
  annual_turnover_by_fy: {
    "2023-24": 0,
    "2024-25": 0,
  },
  currency: "INR",
  years_experience: null,
  gst_registered: null,
  udyam_registered: null,
  udyam_category: "not_applicable",
  dpiit_startup: null,
  other_registrations: [],
  certifications: [],
  available_documents: [],
  self_declared_notes: "",
  is_self_declared: true,
};

export function loadCompanyProfile(): CompanyProfile {
  try {
    const raw = window.localStorage.getItem(PROFILE_STORAGE_KEY);
    if (!raw) return DEFAULT_COMPANY_PROFILE;
    const parsed = JSON.parse(raw) as Partial<CompanyProfile>;
    return {
      ...DEFAULT_COMPANY_PROFILE,
      ...parsed,
      annual_turnover_by_fy: parsed.annual_turnover_by_fy ?? DEFAULT_COMPANY_PROFILE.annual_turnover_by_fy,
      product_categories: Array.isArray(parsed.product_categories) ? parsed.product_categories : [],
      other_registrations: Array.isArray(parsed.other_registrations) ? parsed.other_registrations : [],
      certifications: Array.isArray(parsed.certifications) ? parsed.certifications : [],
      available_documents: Array.isArray(parsed.available_documents) ? parsed.available_documents : [],
      is_self_declared: true,
    };
  } catch {
    return DEFAULT_COMPANY_PROFILE;
  }
}

export function saveCompanyProfile(profile: CompanyProfile): void {
  window.localStorage.setItem(
    PROFILE_STORAGE_KEY,
    JSON.stringify({ ...profile, is_self_declared: true })
  );
}

export function clearCompanyProfile(): void {
  window.localStorage.removeItem(PROFILE_STORAGE_KEY);
}
