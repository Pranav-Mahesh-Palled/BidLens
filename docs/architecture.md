# Architecture — Tender Revision Impact & Readiness Workbench

**Version:** 1.0 — Locked MVP Architecture  
**Date:** 3 December 2026

## 1. Architectural approach

Use a small, stateless web application. The browser manages the user experience and local company profile. FastAPI validates the files, extracts page text, invokes one structured-output model workflow, verifies source evidence, and performs deterministic profile comparisons. No database, authentication service, vector store, agent framework or background worker is required for the first submission.

## 2. High-level architecture

```text
┌──────────────────────────────────────────────┐
│ Browser — React + TypeScript + Vite           │
│                                              │
│ Upload PDFs · Company profile · Results UI   │
│ Evidence view · Action list · Print report   │
│ Company profile stored in localStorage       │
└──────────────────────┬───────────────────────┘
                       │ HTTPS / JSON + multipart
                       ▼
┌──────────────────────────────────────────────┐
│ FastAPI backend — Render                     │
│                                              │
│ 1. Request/file validation                   │
│ 2. Page-by-page PDF text extraction          │
│ 3. Gemini structured extraction              │
│ 4. Pydantic schema validation                │
│ 5. Evidence page/quote verification          │
│ 6. Amendment mapping and conservative diff   │
│ 7. Deterministic profile comparison          │
│ 8. Response assembly                         │
└──────────────────────┬───────────────────────┘
                       │ HTTPS, server-side key
                       ▼
┌──────────────────────────────────────────────┐
│ Google Gemini API                            │
│ Extract requirements and amendment items     │
│ Return schema-constrained JSON               │
│ No tools or authority to make final decisions│
└──────────────────────────────────────────────┘
```

## 3. Proposed repository structure

```text
project-root/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── types/
│   │   └── utils/
│   ├── public/
│   ├── package.json
│   └── vite.config.ts
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   ├── schemas/
│   │   ├── services/
│   │   │   ├── pdf_extraction.py
│   │   │   ├── gemini_client.py
│   │   │   ├── requirement_extraction.py
│   │   │   ├── amendment_analysis.py
│   │   │   ├── evidence_verification.py
│   │   │   └── profile_matching.py
│   │   └── core/
│   │       ├── config.py
│   │       ├── security.py
│   │       └── errors.py
│   ├── tests/
│   └── requirements.txt
│
├── docs/
│   ├── research/
│   │   ├── simplefiletools-investigation.md
│   │   └── india-goods-tender-domain.md
│   ├── spec.md
│   ├── architecture.md
│   └── WORKLOG.md
├── README.md
├── .env.example
└── .gitignore
```

The exact module boundaries may be simplified during implementation, but avoid creating unnecessary services or packages.

## 4. Technology choices

| Layer | Choice | Reason |
|---|---|---|
| Frontend | React + TypeScript + Vite | Fast to build, familiar, suitable for a polished single-page workflow |
| Styling | Tailwind CSS | Rapid responsive UI without a large component framework |
| Backend | Python FastAPI | Straightforward file upload/API contracts and Python AI ecosystem |
| PDF text | pypdf | Lightweight page-by-page text extraction; MVP intentionally excludes OCR |
| AI SDK | Google GenAI Python SDK | Direct Gemini API integration |
| Structured outputs | Pydantic | Runtime validation of AI response schemas |
| AI model | Configurable via `GEMINI_MODEL` (default `gemini-3.8-flash`) | `gemini-3.8-flash` verified in official Google AI docs (`ai.google.dev/gemini-api/docs/models`); live API call depends on runtime `GEMINI_API_KEY` |
| Frontend hosting | Vercel | Static Vite deployment |
| Backend hosting | Render | Straightforward FastAPI web service deployment |
| Persistence | Browser localStorage only | No database needed for a single-user, stateless MVP |
| Tests | pytest + HTTPX/FastAPI TestClient; frontend unit tests; Playwright smoke test if time permits | Validate deterministic logic, API and primary workflow |

## 5. Backend request lifecycle

1. Validate multipart request, PDF magic bytes, MIME type and upload limits.
2. Read each PDF page into a page-indexed text representation.
3. Reject documents with no usable text layer.
4. Build page-labelled source text; do not concatenate away page boundaries.
5. Send the original tender text and, if supplied, the amendment text to Gemini for schema-constrained extraction.
6. Validate model output with Pydantic.
7. Verify page numbers exist, evidence quotations appear in the corresponding extracted page after safe whitespace normalization, and numeric values/units agree with the supporting quotation.
8. Mark failed quotation or numeric checks `quote_verified = false` / `manual_review_required = true`; never silently accept them as verified.
9. Link amendment items to original requirements only where the returned source evidence and mapping are defensible (including delta `Previous Clause -> Amendment Clause` pairs); otherwise classify as `AMBIGUOUS` with `manual_review_required = true`.
10. Run deterministic company-profile comparisons yielding only `MEETS_DECLARED_PROFILE`, `POTENTIAL_GAP`, `INFORMATION_MISSING`, or `MANUAL_REVIEW_REQUIRED`.
11. Return the result and discard temporary document data in a `finally` cleanup path.

## 6. Design constraints

- No LangChain/LangGraph or multi-agent setup for the MVP.
- No vector database: all analysis is bounded to one tender and one amendment.
- No PostgreSQL/Supabase: no server-side user data must persist.
- No OCR: scanned/image-only PDFs are explicitly unsupported in v1.
- No live tender scraping or portal integration.
- No model-generated eligibility verdicts.
- No automatic legal/regulatory exemption logic.

## 7. Configuration

Backend environment variables:

- `GEMINI_API_KEY` — secret; backend only.
- `GEMINI_MODEL` — model ID; configurable.
- `FRONTEND_ORIGIN` — exact deployed frontend origin.
- `MAX_UPLOAD_MB` — maximum size per file.
- `MAX_TOTAL_PAGES` — total page cap across uploaded documents.
- `REQUEST_TIMEOUT_SECONDS` — bounded analysis timeout.
- `RATE_LIMIT_PER_MINUTE` — simple per-IP request limit.

Frontend environment variable:

- `VITE_API_BASE_URL` — deployed API base URL.

## 8. Deployment topology

- Deploy `frontend/` as a Vercel static application.
- Deploy `backend/` as one Render web service.
- Configure `GEMINI_API_KEY` as a Render secret.
- Set `FRONTEND_ORIGIN` to the Vercel production URL.
- Set `VITE_API_BASE_URL` to the Render service URL.
- Test cold-start behaviour, health endpoint, CORS, file upload and full analysis on the deployed services.

## 9. Main risks and mitigations

| Risk | Mitigation |
|---|---|
| Gemini quota or latency | Small demo document, bounded request size, clear retry message, one warm-up before demo |
| Hallucinated evidence | Page/quote verification; unverified items cannot appear as verified |
| Ambiguous amendment wording | `manual_review` state; no inferred deletion |
| Scanned PDFs | Detect no text layer and reject clearly |
| Large PDFs | Per-file size, page and text limits |
| Render cold start | Visible loading/warm-up state; run smoke test before presentation |
| Sensitive uploads | Public-document-only demo notice; no server persistence; no raw content logs |
| Name collision | Do not use BidLens as the public product name; finalise a distinct name after checking |

## 10. Phase plan (five meaningful phases)

### Phase 1 — Specification, REA setup and reverse-engineering evidence
**Objective:** Freeze the product boundaries and complete the workshop's REA exercise before broad implementation.

Deliverables:
- `docs/spec.md` and `docs/architecture.md` aligned with Phase 1 research.
- REA configured in Antigravity and verified with `binary_session` (completed).
- Evidence-backed analysis of SimpleFileTools PDF Compare in `docs/research/simplefiletools-investigation.md` (completed, with `api.simplefiletools.com` timeout limitation documented).
- `docs/WORKLOG.md` tracking Phase 1 checkpoints (completed).
- Initial Git research checkpoint commit `96f854c` on `main` (completed).

Acceptance:
- REA connection is visible to Antigravity and a real REA inspection completed. (Completed)
- Findings distinguish observed behaviour from public documentation and unverified features. (Completed)
- Documentation alignment committed and pushed to GitHub.

### Phase 2 — Foundation and document ingestion
**Objective:** Establish the deployable app shell and reliable PDF-to-page-text pipeline.

Deliverables:
- React/Vite frontend and FastAPI backend.
- Health endpoint and environment configuration.
- Original tender and optional amendment upload.
- PDF validation, page extraction and clear unsupported-scan/oversize errors.
- Responsive upload and company-profile forms.

Acceptance:
- A valid searchable PDF reaches the backend and is parsed page-by-page.
- Invalid, oversized and scanned PDFs are rejected with actionable errors.
- Frontend and backend run from documented commands.

### Phase 3 — AI extraction and evidence verification
**Objective:** Extract structured requirements and amendment statements with evidence.

Deliverables:
- Pydantic schemas.
- Gemini client and bounded prompts.
- Requirement extraction for base tender.
- Amendment extraction and candidate mapping.
- Page and quotation verifier.

Acceptance:
- Valid model outputs pass schema validation.
- Incorrect page references and non-matching quotations are flagged.
- Provider timeout, quota and malformed-output tests pass.
- AI outputs do not directly decide eligibility.

### Phase 4 — Deterministic readiness comparison and complete UX
**Objective:** Turn extracted information into an explainable user workflow.

Deliverables:
- Amendment change ledger.
- Deterministic company-profile comparison.
- Unknown/manual-review states.
- Action checklist and result dashboard.
- Print-friendly report and demo scenario.

Acceptance:
- The primary flow works from upload through report export.
- Missing profile values remain unknown.
- A corrigendum's omitted clauses are not treated as deletions.
- Every displayed conclusion is accompanied by evidence or a visible limitation.

### Phase 5 — Quality gates, deployment and submission
**Objective:** Release a stable public prototype and prepare the submission.

Deliverables:
- Unit/integration/E2E and failure-path tests.
- Vercel + Render production deployment.
- Public GitHub repository and setup README.
- Screenshots and short demo script/video if required by the actual form/workshop instructions.
- Final submission field-by-field content.

Acceptance:
- Production smoke tests pass.
- The public live link and GitHub repository are accessible in an incognito session.
- No critical/high-severity defect remains in the main workflow.
- Submission claims match the deployed product and verified REA exercise.

## 11. Deadline guardrail

The deadline is 6 December 2026 at 11:59 PM IST. Do not add new capabilities after the primary workflow works. OCR, multi-amendment support, authentication, portal scraping and bid generation remain excluded unless every MUST HAVE acceptance criterion is already satisfied.
