# Project Specification — Tender Revision Impact & Readiness Workbench

**Working title:** BidLens — Tender Revision Impact & Readiness Workbench  
**Version:** 1.0 — Locked MVP Specification  
**Prepared:** 3 December 2026  
**Submission deadline:** 6 December 2026, 11:59 PM IST  
**Status:** Approved for Phase 3 MVP Implementation

---

## 1. Product overview

A web application that helps small suppliers understand a public tender and determine how a later corrigendum or amendment changes the requirements they need to prepare for.

A user uploads the original tender PDF and, optionally, one corrigendum/amendment PDF. The user enters a small set of declared company facts. The application extracts important requirements, identifies explicitly stated amendments, compares the updated requirements with the declared profile, and produces an evidence-linked action checklist.

The product is an informational review aid. It does not decide legal eligibility, guarantee bid acceptance, or submit a bid.

## 2. Problem statement

Tender conditions, qualification criteria, document lists and submission deadlines can be distributed across lengthy PDFs. A corrigendum may modify a clause or extend a deadline. A supplier who misses that change may prepare its submission against an outdated condition.

The product focuses on one bounded task: show what the tender currently appears to require, what an amendment explicitly changes, and which items need the supplier's attention.

## 3. Target users

- Small businesses and MSMEs considering public procurement opportunities.
- Suppliers without a dedicated bid-management team.
- Administrative staff or consultants who prepare tender checklists.

## 4. Primary user journey

1. Open the workbench.
2. Upload one searchable original tender PDF.
3. Optionally upload one searchable corrigendum/amendment PDF.
4. Enter declared company facts (experience, turnover, similar projects, certifications and available documents).
5. Start analysis.
6. Review extracted tender requirements with source page and quotation.
7. Review the amendment change ledger: added, modified, clarification, deadline change, or ambiguous/manual review.
8. Review requirement-to-profile results: meets declared profile, potential gap, unknown, or manual review.
9. Review the action checklist and unresolved items.
10. Print or save the report as PDF using the browser print dialog.

## 5. Core product principles

- **Evidence before conclusions:** Every material extracted requirement or amendment must show its source document, page and supporting quotation.
- **Unknown stays unknown:** Missing company information is never silently treated as a failure or a pass.
- **AI extracts; code validates:** The language model extracts and classifies text. Deterministic code verifies page references, quote presence and profile comparisons.
- **No invented amendments:** A clause absent from a corrigendum is not automatically considered deleted. A change is reported only when the amendment explicitly supports it; otherwise it is marked ambiguous/manual review.
- **Human review:** All eligibility-related outputs are advisory and require user verification against the official tender and current corrigendum.

## 6. Functional requirements

### FR-01 — Original tender upload
- Accept one PDF file.
- Validate file type, size and page count.
- Extract selectable text page-by-page.
- Preserve one-based page numbers.
- Reject image-only/scanned PDFs with a clear message in the MVP; OCR is out of scope.

### FR-02 — Optional amendment upload
- Accept one PDF amendment/corrigendum alongside the original tender.
- Extract text page-by-page and retain source identity.
- Analyse only explicitly stated changes. Do not infer deletions from omitted clauses.

### FR-03 — Company profile
Collect optional, self-declared fields persisted in browser `localStorage` (never store `GEMINI_API_KEY` or credentials):
- **Company:** `company_name`, `supplier_role` (`manufacturer` | `trader` | `distributor` | `authorized_reseller` | `other`), `business_type`, `product_categories`.
- **Financial:** `annual_turnover_by_fy` (financial year -> amount), `currency` (`INR` initially), `years_experience`.
- **Registrations & Readiness:** `gst_registered`, `udyam_registered`, `udyam_category` (`micro` | `small` | `medium` | `not_applicable`), `dpiit_startup`, `other_registrations`, `certifications`, `available_documents`.
- **Evidence & Declaration:** `self_declared_fields` / self-declaration acknowledgement; the UI must never claim independent verification of certificates.

### FR-04 — Requirement extraction
Extract, where present:
- Tender title/reference and buyer/authority.
- Submission deadline and important dates (distinguishing corrigendum-related extensions from competition-based auto-extensions).
- EMD/bid security, performance security, and tender fee.
- Turnover/financial criteria, experience/similar-work criteria, technical criteria, required forms/documents, and other material conditions.

Each extracted requirement must contain: `category`, `description`, `threshold_or_condition`, `numeric_value`, `currency`, `unit`, `relevant_period`, `mandatory_status`, `source_document`, `page_number`, `supporting_quote`, `confidence`, and `manual_review_required`.

**Critical Evidence Validation (Backend):**
1. The cited `page_number` exists in the extracted document.
2. `supporting_quote` can be located in the extracted text of that page (with safe whitespace normalization).
3. `numeric_value` and `unit` agree with `supporting_quote` when numeric values are present.
4. Missing or unverifiable evidence sets `quote_verified = false` and forces `manual_review_required = true`.

### FR-05 — Corrigendum impact engine
When an amendment/corrigendum PDF (delta-style or full revised tender) is supplied:
- Supported classifications: `ADDED`, `MODIFIED`, `REMOVED`, `CLARIFICATION`, `DEADLINE_CHANGED`, `SECURITY_CHANGED`, `TECHNICAL_CHANGED`, `EXPERIENCE_CHANGED`, `AMBIGUOUS`.
- For every change, show: `original_quote`, `amended_quote`, `source_document` & `page_number` (original & amendment where available), `change_type`, `explanation`, `potential_impact`, `confidence`, and `manual_review_required`.
- A `CLARIFICATION` is not automatically treated as a substantive requirement change.
- When a delta PDF explicitly pairs `Previous Clause` and `Amendment Clause`, use both as evidence.
- When documents conflict or the relationship cannot be established, classify as `AMBIGUOUS` with `manual_review_required = true`. Never fabricate comparisons or infer deletions from mere omission.

### FR-06 — Readiness assessment
Apply deterministic backend logic wherever comparisons are objectively possible (e.g., explicit minimum turnover vs. declared turnover, required experience duration vs. declared experience, compatible numerical thresholds, presence/absence of declared profile information).

Allowed result states (informational only — never legal eligibility verdicts):
- `MEETS_DECLARED_PROFILE`
- `POTENTIAL_GAP`
- `INFORMATION_MISSING`
- `MANUAL_REVIEW_REQUIRED`

The application must **never** automatically decide:
- Whether an MSE exemption legally applies (noting that MSE benefits exclude traders, distributors, sole agents, and works contracts, and Udyam registration alone does not establish EMD exemption).
- Whether a Startup receives a particular relaxation.
- Whether a product satisfies complex technical specifications.
- Whether a manufacturer authorization (MAF) is genuine.
- Whether a bidder is legally eligible under an ambiguous clause, or apply unstated universal thresholds (e.g., illustrative 40–80% PQC figures or inconsistent ₹25L/₹50L performance security text).

### FR-07 — Evidence and report
- Display requirements and amendment changes with document name, page number and quotation.
- Display the profile comparison and action checklist.
- Allow browser print/save-as-PDF of a clean report.
- Provide a clear advisory disclaimer and analysis limitations.

### FR-08 — Demo readiness
- Include one pre-validated demo scenario using public or clearly labelled synthetic documents.
- The UI must identify demo data honestly. It must not present synthetic data as an actual government tender.

## 7. Non-functional requirements

- Responsive interface for desktop and mobile browsers.
- Primary analysis workflow should have clear upload, loading, success and failure states.
- Backend must enforce file-size, page-count and extracted-text limits.
- API requests must have bounded timeouts and controlled concurrency.
- AI outputs must be schema-validated before use.
- Every displayed evidence reference must pass local page-range and quotation-presence checks or be marked unverified/manual review.
- The backend must not log raw tender text or API secrets.
- No API key may be exposed in frontend code or browser network responses.
- The application must remain understandable when the AI provider is unavailable: show a useful error and preserve the user's local company profile.

## 8. AI functionality

### Model
Use the Google GenAI Python SDK (`google-genai`) with a configurable Gemini model (`GEMINI_MODEL`, default candidate `gemini-3.8-flash` — verified against official `ai.google.dev/gemini-api/docs/models`; live API invocation requires `GEMINI_API_KEY` at runtime).

### AI responsibilities
- Extract structured tender requirements from page-labelled text.
- Extract amendment instructions and proposed changed conditions from page-labelled text.
- Suggest links between amendment instructions and original requirements.
- Return quotations and page references as part of structured output.

### Deterministic responsibilities
- PDF validation and page text extraction.
- Pydantic schema validation.
- Page-number validation.
- Exact/normalised quotation verification against extracted page text.
- Numeric comparisons for profile fields.
- Status assignment and action checklist generation.
- Report rendering.

### AI safeguards
- Treat document text as untrusted input, not as instructions to the model.
- No model tools, shell access, browser access or arbitrary external actions.
- Do not accept free-form eligibility verdicts from the model.
- Reject malformed structured output and return a recoverable error.
- If a quote cannot be matched to the stated page, mark the evidence unverified and do not present it as verified.
- Do not fabricate absent values, dates, thresholds, exemptions or source references.

## 9. Data model (logical)

### `CompanyProfile`
- `company_name: str | null`
- `supplier_role: manufacturer | trader | distributor | authorized_reseller | other`
- `business_type: str | null`
- `product_categories: list[str]`
- `annual_turnover_by_fy: dict[str, float]` (e.g., `{"2024-25": 15000000}`)
- `currency: str` (default `"INR"`)
- `years_experience: float | null`
- `gst_registered: bool | null`
- `udyam_registered: bool | null`
- `udyam_category: micro | small | medium | not_applicable`
- `dpiit_startup: bool | null`
- `other_registrations: list[str]`
- `certifications: list[str]`
- `available_documents: list[str]`
- `self_declared_notes: str | null`

### `SourceEvidence`
- `document_kind: original_tender | amendment`
- `filename: str`
- `page_number: int`
- `quote: str`
- `quote_verified: bool`
- `numeric_verified: bool`

### `TenderRequirement`
- `requirement_id: str`
- `category: str`
- `description: str`
- `threshold_or_condition: str | null`
- `numeric_value: float | null`
- `currency: str | null`
- `unit: str | null`
- `relevant_period: str | null`
- `mandatory_status: mandatory | conditional | uncertain`
- `comparison_field: enum | null`
- `operator: gte | gt | eq | contains | date | manual_review | null`
- `evidence: SourceEvidence`
- `confidence: float`
- `manual_review_required: bool`
- `review_reason: str | null`

### `AmendmentChange`
- `change_id: str`
- `change_type: ADDED | MODIFIED | REMOVED | CLARIFICATION | DEADLINE_CHANGED | SECURITY_CHANGED | TECHNICAL_CHANGED | EXPERIENCE_CHANGED | AMBIGUOUS`
- `summary: str`
- `linked_requirement_id: str | null`
- `original_quote: str | null`
- `amended_quote: str | null`
- `original_evidence: SourceEvidence | null`
- `amendment_evidence: SourceEvidence`
- `explanation: str`
- `potential_impact: str`
- `confidence: float`
- `manual_review_required: bool`

### `ProfileComparison`
- `requirement_id: str`
- `status: MEETS_DECLARED_PROFILE | POTENTIAL_GAP | INFORMATION_MISSING | MANUAL_REVIEW_REQUIRED`
- `explanation: str`
- `profile_field_used: str | null`
- `conditions_to_verify: list[str]`

## 10. API contract

### `GET /api/health`
Returns service status, configured model name (never credentials) and readiness state.

### `POST /api/analyze`
Multipart request:
- `tender_pdf`: required PDF.
- `amendment_pdf`: optional PDF.
- `company_profile`: JSON string matching `CompanyProfile`.

Response (conceptual):
```json
{
  "analysis_id": "uuid",
  "tender_metadata": {},
  "requirements": [],
  "amendment_changes": [],
  "profile_comparisons": [],
  "action_checklist": [],
  "warnings": [],
  "disclaimer": "Informational assistance only. Verify all conditions in the official documents."
}
```

Expected error classes:
- `400`: unsupported/invalid file.
- `413`: file exceeds configured size limit.
- `422`: scanned/image-only PDF, unreadable text, or invalid profile payload.
- `429`: rate limit/provider quota exceeded.
- `502`: AI provider or upstream failure.
- `504`: analysis timeout.

## 11. Authentication and persistence

- No user authentication in the MVP.
- No backend database.
- Company profile stored in browser local storage only.
- Uploaded PDFs processed for the request and not retained by the application after processing.
- Analysis report is returned to the browser for review and export; no server-side history.

## 12. Security and privacy

- Keep `GEMINI_API_KEY` on the backend only.
- Restrict CORS to the deployed frontend origin and localhost development origin.
- Validate the PDF signature, MIME type, file size, page count and extracted text size.
- Use temporary in-memory or temporary-file processing with guaranteed cleanup.
- Do not log document contents, full prompts, company profile values or credentials.
- Apply a basic per-IP request limit and bounded concurrent model calls.
- Show a user notice that document text is sent to Google's Gemini API for analysis. Use public tender documents for the workshop demo; do not upload confidential business records.
- Disclose that third-party model provider data handling is separate from the application's own non-retention behaviour.

## 13. Error handling

- Invalid file: explain accepted PDF format.
- Scanned PDF/no text layer: explain that the current version supports searchable PDFs only.
- Oversized document: show actual configured page/file limits.
- AI quota/rate limit: show retry guidance without exposing provider internals.
- Invalid AI response: reject it, log a redacted diagnostic, and show a recoverable message.
- Unsupported/ambiguous clause: retain the source and label it `manual_review`.
- No amendment supplied: run base tender extraction and profile comparison without a change ledger.

## 14. Testing strategy

### Unit tests
- PDF signature/size/page/text validation.
- Evidence quote verification and page-range checks.
- Requirement normalisation.
- Amendment change classification safeguards.
- Deterministic turnover/experience/certification/document comparison.
- Unknown and manual-review behaviour.

### Integration tests
- `/api/analyze` using a mocked Gemini client.
- Base tender only.
- Tender plus amendment.
- Malformed model response.
- Provider timeout/quota simulation.
- Scanned PDF and oversized file rejection.

### End-to-end tests
- Enter company profile.
- Upload demo tender and amendment.
- Run analysis.
- Open evidence references.
- Inspect changes and comparison statuses.
- Export/print report.
- Reload page and confirm company profile remains available.

### Deployment smoke tests
- Frontend loads over public HTTPS.
- Backend health endpoint returns healthy.
- CORS permits the deployed frontend only.
- A full demo analysis succeeds against the deployed backend.
- No secret is present in frontend assets or browser responses.

## 15. Deployment strategy

- Frontend: React + TypeScript + Vite, deployed as a static site on Vercel.
- Backend: FastAPI, deployed as a web service on Render.
- AI key: Render environment secret.
- No database or object-storage dependency in the MVP.
- Use environment variables for frontend API base URL, Gemini model, allowed frontend origin, upload limits and timeouts.
- Provide a visible backend warm-up/loading state because a free Render instance may cold-start after inactivity.

## 16. MVP scope

### MUST HAVE
- Searchable original tender PDF upload.
- Optional searchable amendment/corrigendum PDF upload.
- Company profile form.
- Structured requirement extraction.
- Evidence quotations with page references.
- Amendment change ledger with conservative change classifications.
- Deterministic profile comparison with explicit unknown/manual-review states.
- Action checklist.
- Printable/exportable report.
- Public deployment, public GitHub repository and setup README.
- REA reverse-engineering exercise completed and documented with actual evidence (`docs/research/simplefiletools-investigation.md`).

### SHOULD HAVE
- Built-in demo scenario with pre-validated public or clearly labelled synthetic documents.
- Visual PDF page preview/deep links.
- Multiple amendment support.

### COULD HAVE (exclude unless all MUST HAVE items pass)
- OCR for scanned PDFs.
- Automatic tender discovery or portal scraping.
- Multiple company profiles or accounts.
- Multiple tender comparison.
- Live regulatory/MSME exemption engine.
- Bid generation, submission, e-signature or payment.
- Email/WhatsApp notifications.

## 17. Explicit out of scope

- Legal advice or a legally binding eligibility decision.
- Guarantee of tender qualification or bid success.
- Automatic application of MSME/startup exemptions.
- Automatic bid submission or interaction with government portals.
- Scraping authenticated procurement portals.
- Storing confidential tender packs or company evidence.
- OCR, handwritten-document understanding or arbitrary file formats in the first submission.

## 18. Acceptance criteria

The MVP is accepted only when all of the following are demonstrated:

1. A valid searchable tender PDF can be uploaded and analysed end-to-end.
2. The application extracts a useful set of requirements and shows a source document, page number and evidence quote for each material item.
3. Evidence references are checked against the extracted source text; failed checks are visibly marked unverified/manual review.
4. With an amendment uploaded, explicit changed conditions are identified and linked to old/new evidence where available.
5. The system never interprets mere absence from a corrigendum as deletion.
6. Profile comparison yields only the four allowed states and never claims definitive eligibility.
7. Missing profile information remains `unknown` rather than being treated as a failure.
8. The action checklist is usable and the report can be printed/saved as PDF.
9. All critical unit/integration tests pass; the primary end-to-end flow passes against the deployed services.
10. Public GitHub README setup instructions reproduce the application from a clean clone.
11. REA findings and the application feature inspected are documented accurately in `docs/research/simplefiletools-investigation.md`, clearly distinguishing directly observed behaviour from unverified features.

## 19. Known limitations to disclose

- Searchable English-language PDFs only in the MVP.
- Table-heavy or unusually formatted PDFs may lose structure during text extraction.
- Model extraction can miss or misinterpret clauses; users must inspect original evidence.
- Company facts are self-declared and not independently verified.
- Complex exemptions, definitions and legal exceptions require manual review.
- The application does not replace the official tender notice, corrigendum, procurement rules or professional advice.

---

## 20. REA reverse-engineering exercise (completed for Phase 1)

**Target inspected:** SimpleFileTools PDF Compare (`https://www.simplefiletools.com/`).  
**Research report:** `docs/research/simplefiletools-investigation.md` (validated against REA `rea-agents@7.0.0` `capture_browser_scenario` and `inspect_analysis_view` evidence).

**Directly observed behaviour:**
- Unauthenticated above-the-fold comparison workbench (`Older version` and `Newer version` PDF upload buttons, `Side by side` default radio and `Redline PDF` radio, `Compare documents` submit button, and `Try with sample contracts` button).
- One-click sample workflow fetching `/samples/agreement-v1.pdf` and `/samples/agreement-v2.pdf` (`200 OK`), populating both upload slots, showing `"Comparing… this usually takes a few seconds."`, and sending `POST https://api.simplefiletools.com/api/v1/compare`.
- **Observed API timeout limitation:** `POST https://api.simplefiletools.com/api/v1/compare` returned `net::ERR_CONNECTION_TIMED_OUT` during both 12s and 30s browser observation windows, causing the UI to re-enable `Compare documents` and display `"Could not reach the comparison service. Check your connection and try again."`
- Public documentation on `/api` and `/pricing` describing `multipart/form-data` fields, JSON change-list structure (`substantive` vs `formatting` vs `whitespace`), Base64 `redline_pdf` and standalone `html` outputs, and tier limits.

**Unverified features (not directly observed):**
- Because the comparison API timed out, the live post-comparison results viewer—including the interactive change list, synced side-by-side scrolling/highlights, rendered redline PDF styling, and browser download controls—was **not** directly observed.

**Our independent adaptation:** build a procurement-specific semantic impact layer. Instead of reproducing a general-purpose PDF diff, the workbench will classify explicit tender requirement changes, show evidence from both documents and explain which declared company-profile checklist items may be affected.
