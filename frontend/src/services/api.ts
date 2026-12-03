import { AnalysisResponse, CompanyProfile, HealthResponse } from "../types/bidlens";

const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/+$/, "") || "http://localhost:8000";

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE}/api/health`);
  if (!res.ok) {
    throw new Error(`Health check failed (${res.status})`);
  }
  return res.json() as Promise<HealthResponse>;
}

export async function analyzeTender(params: {
  tenderPdf: File;
  amendmentPdf?: File | null;
  companyProfile: CompanyProfile;
}): Promise<AnalysisResponse> {
  const formData = new FormData();
  formData.append("tender_pdf", params.tenderPdf);
  if (params.amendmentPdf) {
    formData.append("amendment_pdf", params.amendmentPdf);
  }
  formData.append("company_profile", JSON.stringify(params.companyProfile));

  const res = await fetch(`${API_BASE}/api/analyze`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    let message = `Analysis failed (HTTP ${res.status}).`;
    try {
      const payload = (await res.json()) as { detail?: string };
      if (payload.detail) {
        message = payload.detail;
      }
    } catch {
      // Keep fallback message
    }
    throw new Error(message);
  }

  return res.json() as Promise<AnalysisResponse>;
}
