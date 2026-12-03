import React, { useEffect, useState } from "react";
import { CompanyProfileForm } from "./components/CompanyProfileForm";
import {
  ChangeLedgerView,
  EvidenceView,
  ReadinessView,
  ReportView,
  RequirementsView,
} from "./components/ResultsViews";
import { analyzeTender, fetchHealth } from "./services/api";
import {
  clearCompanyProfile,
  DEFAULT_COMPANY_PROFILE,
  loadCompanyProfile,
  saveCompanyProfile,
} from "./services/profileStorage";
import { AnalysisResponse, CompanyProfile, HealthResponse } from "./types/bidlens";
import { SYNTHETIC_DEMO_ANALYSIS, SYNTHETIC_DEMO_PROFILE } from "./utils/demoData";

type ViewId =
  | "dashboard"
  | "upload"
  | "profile"
  | "progress"
  | "requirements"
  | "changes"
  | "readiness"
  | "evidence"
  | "report";

const SERVER_PIPELINE_STAGES = [
  "Validate PDF signature, upload size limits, and searchable text",
  "Extract page-indexed text from uploaded PDF(s)",
  "Run structured AI requirement & corrigendum extraction",
  "Verify source page numbers, quotations, and numeric/unit agreement",
  "Evaluate deterministic supplier readiness",
];

export const App: React.FC = () => {
  const [view, setView] = useState<ViewId>("dashboard");
  const [profile, setProfile] = useState<CompanyProfile>(() => loadCompanyProfile());
  const [tenderFile, setTenderFile] = useState<File | null>(null);
  const [amendmentFile, setAmendmentFile] = useState<File | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [analysis, setAnalysis] = useState<AnalysisResponse | null>(null);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    fetchHealth()
      .then((h) => {
        if (active) setHealth(h);
      })
      .catch(() => {
        if (active) setHealthError("Backend offline or waking up");
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!isAnalyzing) return;
    const timer = window.setInterval(() => {
      setElapsedSeconds((prev) => prev + 1);
    }, 1000);
    return () => window.clearInterval(timer);
  }, [isAnalyzing]);

  const handleProfileChange = (next: CompanyProfile) => {
    setProfile(next);
    saveCompanyProfile(next);
  };

  const handleProfileReset = () => {
    clearCompanyProfile();
    setProfile(DEFAULT_COMPANY_PROFILE);
  };

  const validatePdfSelection = (file: File | null): string | null => {
    if (!file) return null;
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      return `Unsupported file "${file.name}". Please upload a searchable .pdf file.`;
    }
    const maxMb = health?.max_upload_mb ?? 15;
    if (file.size > maxMb * 1024 * 1024) {
      return `File "${file.name}" exceeds the ${maxMb} MB limit.`;
    }
    return null;
  };

  const handleRunAnalysis = async (e: React.FormEvent) => {
    e.preventDefault();
    setUploadError(null);

    if (!tenderFile) {
      setUploadError("Please select an original tender PDF before starting analysis.");
      return;
    }
    const tenderErr = validatePdfSelection(tenderFile);
    if (tenderErr) {
      setUploadError(tenderErr);
      return;
    }
    const amendErr = validatePdfSelection(amendmentFile);
    if (amendErr) {
      setUploadError(amendErr);
      return;
    }

    setIsAnalyzing(true);
    setElapsedSeconds(0);
    setView("progress");

    try {
      const result = await analyzeTender({
        tenderPdf: tenderFile,
        amendmentPdf: amendmentFile,
        companyProfile: profile,
      });
      setAnalysis(result);
      setView("changes");
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Unexpected analysis error.";
      setUploadError(msg);
      setView("upload");
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleLoadSyntheticDemo = () => {
    handleProfileChange(SYNTHETIC_DEMO_PROFILE);
    setAnalysis(SYNTHETIC_DEMO_ANALYSIS);
    setUploadError(null);
    setView("readiness");
  };

  const navItems: { id: ViewId; label: string; count?: number; needsResult?: boolean }[] = [
    { id: "dashboard", label: "1. Dashboard" },
    { id: "upload", label: "2. Tender Upload" },
    { id: "profile", label: "3. Company Profile" },
    { id: "progress", label: "4. Analysis Progress" },
    { id: "requirements", label: "5. Requirements", count: analysis?.requirements.length, needsResult: true },
    { id: "changes", label: "6. Change Ledger", count: analysis?.amendment_changes.length, needsResult: true },
    { id: "readiness", label: "7. Readiness", count: analysis?.profile_comparisons.length, needsResult: true },
    { id: "evidence", label: "8. Evidence Audit", count: analysis?.evidence_summary.verified_requirements, needsResult: true },
    { id: "report", label: "9. Report Export", needsResult: true },
  ];

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <span className="brand-badge">BL</span>
          <div>
            <h1 className="brand-title">BidLens</h1>
            <p className="brand-sub">Tender Revision Impact &amp; Readiness Workbench</p>
          </div>
        </div>
        <div className="health-pill">
          {health
            ? `API Ready · Model: ${health.configured_model}${health.gemini_configured ? "" : " (Key unset)"}`
            : healthError ?? "Checking API..."}
        </div>
      </header>

      <div className="workspace">
        <nav className="sidebar" aria-label="Workbench navigation">
          {navItems.map((item) => (
            <button
              key={item.id}
              type="button"
              className={`nav-btn ${view === item.id ? "active" : ""}`}
              onClick={() => setView(item.id)}
              disabled={item.needsResult && !analysis}
            >
              <span>{item.label}</span>
              {typeof item.count === "number" && <span className="nav-count">{item.count}</span>}
            </button>
          ))}
        </nav>

        <main className="main-content">
          {analysis?.is_synthetic_demo && (
            <div className="banner banner-warning">
              <strong>Synthetic Demo Mode:</strong> Viewing clearly labeled synthetic fixture data modeled on typical GeM goods workflows—not a live tender or Gemini API response.
            </div>
          )}

          {view === "dashboard" && (
            <div>
              <div className="card">
                <h2>Welcome to BidLens</h2>
                <p>
                  BidLens helps MSMEs and small suppliers review Indian government goods tenders, spot what a corrigendum explicitly changes, and compare numeric/statutory criteria against a self-declared company profile—with every claim backed by page numbers and verbatim quotes.
                </p>
                <div className="banner banner-info">
                  <strong>Informational Tool Only:</strong> BidLens does not determine legal eligibility, auto-apply MSE/Startup exemptions, or submit bids. Automated extraction may miss clauses or misread complex tables—always review the full original tender and corrigendum directly. Public searchable PDFs only (no OCR in MVP).
                </div>
                <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
                  <button type="button" className="btn btn-primary" onClick={() => setView("upload")}>
                    Upload Tender PDFs
                  </button>
                  <button type="button" className="btn btn-secondary" onClick={() => setView("profile")}>
                    Edit Company Profile
                  </button>
                  <button type="button" className="btn btn-secondary" onClick={handleLoadSyntheticDemo}>
                    Load Synthetic Demo Preview (Offline Fixture)
                  </button>
                </div>
              </div>

              <div className="grid-2">
                <div className="card">
                  <h3>Supported Workflow</h3>
                  <ol style={{ paddingLeft: "1.2rem", margin: 0 }}>
                    <li>Upload a searchable original tender PDF (required).</li>
                    <li>Optionally upload one corrigendum/amendment PDF (delta or revised).</li>
                    <li>Review or update your local browser Company Profile.</li>
                    <li>Inspect verified requirements, change ledger, readiness gaps, and export a report.</li>
                  </ol>
                </div>
                <div className="card">
                  <h3>Evidence &amp; Verification Safeguards</h3>
                  <ul style={{ paddingLeft: "1.2rem", margin: 0 }}>
                    <li>Every extracted requirement must pass page-range and quote verification.</li>
                    <li>Unverifiable quotes or ambiguous clauses force <code>MANUAL_REVIEW_REQUIRED</code>.</li>
                    <li>Omissions from a delta corrigendum are never treated as deletions.</li>
                    <li>Uploaded PDFs are discarded immediately after analysis.</li>
                  </ul>
                </div>
              </div>
            </div>
          )}

          {view === "upload" && (
            <div className="card">
              <h2>Upload Tender &amp; Corrigendum PDFs</h2>
              <p style={{ color: "var(--text-muted)", fontSize: "0.9rem" }}>
                Upload searchable English/bilingual PDFs (max {health?.max_upload_mb ?? 15} MB per file, {health?.max_total_pages ?? 120} pages combined). Extracted tender text is transmitted to Google&apos;s Gemini API for structured extraction (governed by Google&apos;s API terms); BidLens does not persist uploaded files on its backend. Automated extraction may be incomplete—always review the official tender directly.
              </p>

              {uploadError && (
                <div className="banner banner-danger" role="alert">
                  <strong>Upload / Analysis Error:</strong> {uploadError}
                </div>
              )}

              <form onSubmit={handleRunAnalysis}>
                <div className="grid-2">
                  <div className="field-group">
                    <label htmlFor="tender_pdf">Original Tender PDF (Required)</label>
                    <input
                      id="tender_pdf"
                      type="file"
                      accept=".pdf,application/pdf"
                      onChange={(e) => {
                        setUploadError(null);
                        setTenderFile(e.target.files?.[0] ?? null);
                      }}
                    />
                    {tenderFile && (
                      <small style={{ color: "var(--text-muted)" }}>
                        Selected: {tenderFile.name} ({(tenderFile.size / 1024).toFixed(1)} KB)
                      </small>
                    )}
                  </div>

                  <div className="field-group">
                    <label htmlFor="amendment_pdf">Corrigendum / Revised Tender PDF (Optional)</label>
                    <input
                      id="amendment_pdf"
                      type="file"
                      accept=".pdf,application/pdf"
                      onChange={(e) => {
                        setUploadError(null);
                        setAmendmentFile(e.target.files?.[0] ?? null);
                      }}
                    />
                    {amendmentFile && (
                      <small style={{ color: "var(--text-muted)" }}>
                        Selected: {amendmentFile.name} ({(amendmentFile.size / 1024).toFixed(1)} KB)
                      </small>
                    )}
                  </div>
                </div>

                <div style={{ display: "flex", gap: "0.75rem", marginTop: "0.5rem", flexWrap: "wrap" }}>
                  <button type="submit" className="btn btn-primary" disabled={isAnalyzing}>
                    {isAnalyzing ? "Analyzing..." : "Analyze Tender & Readiness"}
                  </button>
                  <button type="button" className="btn btn-secondary" onClick={handleLoadSyntheticDemo}>
                    Load Synthetic Demo Preview (Offline Fixture)
                  </button>
                </div>
              </form>
            </div>
          )}

          {view === "profile" && (
            <CompanyProfileForm
              profile={profile}
              onChange={handleProfileChange}
              onReset={handleProfileReset}
            />
          )}

          {view === "progress" && (
            <div className="card">
              <h2>Analysis Status</h2>
              {isAnalyzing ? (
                <div>
                  <div className="banner banner-info">
                    <strong>Request in progress ({elapsedSeconds}s elapsed):</strong> Waiting for the backend to complete analysis and return the verified response. Individual server stages are not streamed live; free-tier instances may take a few seconds to wake up.
                  </div>
                  <p style={{ color: "var(--text-muted)", marginBottom: "0.5rem" }}>
                    Pipeline stages executed on the server:
                  </p>
                  <ol style={{ paddingLeft: "1.25rem", color: "var(--text-muted)" }}>
                    {SERVER_PIPELINE_STAGES.map((stage) => (
                      <li key={stage} style={{ marginBottom: "0.35rem" }}>
                        {stage}
                      </li>
                    ))}
                  </ol>
                </div>
              ) : analysis ? (
                <div>
                  <div className="banner banner-info">
                    Analysis complete ({analysis.evidence_summary.total_requirements} requirements, {analysis.evidence_summary.total_changes} corrigendum changes).
                  </div>
                  <button type="button" className="btn btn-primary" onClick={() => setView("changes")}>
                    View Change Ledger
                  </button>
                </div>
              ) : (
                <p style={{ color: "var(--text-muted)" }}>
                  No active analysis running. Go to Tender Upload to analyze PDFs or load the synthetic demo.
                </p>
              )}
            </div>
          )}

          {view === "requirements" && analysis && <RequirementsView analysis={analysis} />}
          {view === "changes" && analysis && <ChangeLedgerView analysis={analysis} />}
          {view === "readiness" && analysis && <ReadinessView analysis={analysis} />}
          {view === "evidence" && analysis && <EvidenceView analysis={analysis} />}
          {view === "report" && analysis && <ReportView analysis={analysis} />}
        </main>
      </div>

      <footer className="disclaimer-footer">
        <strong>Disclaimer:</strong> BidLens is an informational tender review aid—not a legal or procurement eligibility authority. Always verify requirements and corrigenda against official tender documents.
      </footer>
    </div>
  );
};

export default App;
