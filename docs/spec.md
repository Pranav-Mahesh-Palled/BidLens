# Project Specification — Tender Revision Impact & Readiness Workbench

**Working title:** Tender Revision Impact & Readiness Workbench  
**Public product name:** To be finalised after a naming check  
**Version:** 0.1 — draft for review  
**Prepared:** 2 December 2026  
**Submission deadline:** 6 December 2026, 11:59 PM IST  
**Status:** Product scope draft; implementation not authorised yet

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
Collect optional, self-declared fields:
- Business name (optional).
- Years of relevant experience.
- Average annual turnover in INR.
- Number of similar completed projects.
- Certifications (free-text list).
- Available tender documents (checklist/free-text list).
- MSME/Udyam or startup status (self-declared metadata only; no automatic exemption logic).

The profile is saved in the browser's local storage. It is not stored in the backend database because the MVP has no database.

### FR-04 — Requirement extraction
Extract, where present:
- Tender title/reference and buyer/authority.
- Submission deadline and important dates.
- EMD/bid security and tender fee.
- Turnover/financial criteria.
- Experience and similar-work criteria.
- Certifications and technical criteria.
- Required forms and supporting documents.
- Other material conditions that need human review.

Each extracted requirement must contain a category, concise normalized description, mandatory/uncertain status, source document, page number and exact supporting quotation.

### FR-05 — Amendment impact analysis
When an amendment is supplied:
- Extract amendment instructions and their source quotations.
- Link an amendment to an original requirement only when the evidence supports the relationship.
- Classify a change as `added`, `modified`, `clarification`, `deadline_changed`, or `ambiguous`.
- Show old wording/value and new wording/value when both can be established.
- Show the original and amendment source references.
- Mark uncertain mappings for manual review.

### FR-06 — Company profile comparison
Apply deterministic comparisons only to supported structured fields:
- Minimum years of experience.
- Minimum average annual turnover.
- Minimum number/value of similar projects where the tender expresses a clearly parseable threshold.
- Required certifications.
- Required documents.

Allowed result states:
- `meets_declared_profile`
- `potential_gap`
- `unknown`
- `manual_review`

The application must not display a definitive `eligible` or `ineligible` verdict. It must not automatically apply MSME/startup exemptions or interpret complex legal exceptions.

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
Use the Google GenAI Python SDK with a configurable Gemini model (via `GEMINI_MODEL`). Initial candidate `gemini-3.8-flash` is unverified; final model selection is pending official availability, API access, quota, and structured-output validation during Phase 2/3 setup.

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
- `business_name: str | null`
- `years_experience: decimal | null`
- `average_annual_turnover_inr: decimal | null`
- `similar_project_count: int | null`
- `certifications: list[str]`
- `available_documents: list[str]`
- `msme_status: str | null`
- `startup_status: str | null`

### `SourceEvidence`
- `document_kind: original_tender | amendment`
- `filename: str`
- `page_number: int`
- `quote: str`
- `quote_verified: bool`

### `TenderRequirement`
- `requirement_id: str`
- `category: str`
- `description: str`
- `mandatory: bool | unknown`
- `comparison_field: enum | null`
- `operator: gte | gt | eq | contains | date | manual_review | null`
- `expected_value: str | number | null`
- `evidence: SourceEvidence`
- `review_status: verified | unverified | manual_review`

### `AmendmentChange`
- `change_id: str`
- `change_type: added | modified | clarification | deadline_changed | ambiguous`
- `summary: str`
- `linked_requirement_id: str | null`
- `old_value_or_text: str | null`
- `new_value_or_text: str | null`
- `original_evidence: SourceEvidence | null`
- `amendment_evidence: SourceEvidence`
- `review_status: verified | manual_review`

### `ProfileComparison`
- `requirement_id: str`
- `status: meets_declared_profile | potential_gap | unknown | manual_review`
- `explanation: str`
- `profile_field_used: str | null`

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
