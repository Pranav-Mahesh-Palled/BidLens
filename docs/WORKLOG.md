# BidLens Worklog

## 2026-12-03 — Phase 1 Research Validation & Initial Git Checkpoint

- **Date:** 2026-12-03
- **Changes Made:**
  - Reviewed and validated [simplefiletools-investigation.md](research/simplefiletools-investigation.md) against collected REA (`rea-agents@7.0.0`) browser scenario and analysis-view evidence.
  - Separated claims into *Directly Observed Behaviour*, *Public Documentation / Product Claims*, *Reasonable Interpretations*, and *Unverified Assumptions*.
  - Explicitly documented the `POST https://api.simplefiletools.com/api/v1/compare` `net::ERR_CONNECTION_TIMED_OUT` failure as an observed investigation limitation and removed any implication that the live results viewer was inspected.
  - Initialized local Git repository on the `main` branch.
- **Files Added or Modified:**
  - `docs/research/simplefiletools-investigation.md`
  - `docs/WORKLOG.md`
- **Research and Evidence Summary:**
  - Invoked `capture_browser_scenario` (5 runs, Microsoft Edge `158.0.4370.45` with temporary profiles) and `inspect_analysis_view` (4 runs).
  - Verified 5 parent evidence IDs (`ev_dec2c21c5b596f271d5d22a02e47a2089853c2438aaafb274e6edd07b12de364`, `ev_f5ad6a0e2d3cd4b5d0a3258e1196b05ee2538ea78b99a9af8abf9e0612b3b1e0`, `ev_02301dfb938d3a1d617944ceaef10fe361def8dc7402a69ce486128d191b5ed8`, `ev_fec434e525d972daee6a66e78813981154caee3522b60108bfd043f37ab68988`, `ev_4a28f9b275793dddd8c5be963aeea2f61a2f41b637137302c008c606992176fe`) and 7 derived view evidence IDs.
  - Confirmed homepage workbench, sample PDF fetches (`200 OK`), radio mode toggle, `/api` documentation, `/pricing` tiers, and `net::ERR_CONNECTION_TIMED_OUT` on `POST /api/v1/compare`.
- **Validation Performed:**
  - Cross-checked all evidence IDs against saved REA step output logs.
  - Verified `docs/research/simplefiletools-investigation.md` readability and completeness against all 10 required research sections.
  - Verified `git diff` / staged file list for secrets, credentials, and unrelated files.
- **Commit Hash:** `96f854c88c97133266d24dd034fc520f919bb93a` (initial research checkpoint on `main`).
- **Push Status:** Local commit created; superseded by documentation alignment commit below.

## 2026-12-03 — Phase 1 Completion: Documentation Alignment & GitHub Publication

- **Date:** 2026-12-03
- **Changes Made:**
  - Updated `docs/spec.md` Section 8, Section 16, Section 18, and Section 20 to mark the SimpleFileTools REA investigation completed, reference `docs/research/simplefiletools-investigation.md`, document the `POST /api/v1/compare` `net::ERR_CONNECTION_TIMED_OUT` limitation, distinguish directly observed behaviour from unverified features, and mark Gemini model selection as pending live validation.
  - Updated `docs/architecture.md` Section 3, Section 4, and Section 10 to align documentation paths, reference `docs/research/simplefiletools-investigation.md`, mark Phase 1 REA and initial checkpoint deliverables completed, and keep Gemini model selection unpinned pending official availability/quota/structured-output checks.
  - Added `.gitignore` excluding `.env*`, credentials, `node_modules/`, Python caches/venvs, and temporary browser profiles/artifacts.
  - Created public GitHub repository `Pranav-Mahesh-Palled/BidLens` and configured `origin`.
- **Files Added or Modified:**
  - `docs/spec.md`
  - `docs/architecture.md`
  - `docs/WORKLOG.md`
  - `.gitignore`
- **Validation Performed:**
  - Reviewed `git status`, `git diff`, and `.gitignore` exclusions.
  - Verified no secrets, API keys, or credentials are staged.
  - Confirmed `96f854c` research checkpoint is preserved.
- **Commit Hash:** Recorded in this alignment commit on `main` (see `git log -1`).
- **GitHub Repository URL:** `https://github.com/Pranav-Mahesh-Palled/BidLens`
- **Push Status:** Pushed `main` to `origin` and verified remotely.

## 2026-12-03 — Phase 2: Indian Goods Tender Domain Research & Product Validation

- **Scope:** Primary-source procurement domain research, 10-category corrigendum impact classification, supplier profile verification matrix, real-world tender/corrigendum walkthrough, and validation of `docs/spec.md` and `docs/architecture.md` without modifying application code or specification files.
- **Sources Examined:**
  - `https://doe.gov.in/en/manuals` (HTTP 200; confirmed `Manual for Procurement of Goods - Second Edition, 2024` dated `16/08/2024` is the latest Goods manual).
  - `https://doe.gov.in/en/manual-procurement-goods-second-edition-2024` (HTTP 200).
  - `https://doe.gov.in/files/circulars_document/Manual_Goods_2024.pdf` (HTTP 200; 392 PDF pages; Foreword 22 July 2024; GFR/OMs up to June 2024).
  - `https://democppp.nic.in/cppp8/helpdocdisp` (Unreachable — connection failed; `eprocure.gov.in/cppp/helpdocdisp` returned HTTP 404).
  - IIT Hyderabad Public Tenders (`https://iith.ac.in/tenders/`): Real-world GeM goods tender `GEM/2026/B/8125646` (GPU Server, 7 pp.) and Corrigendum `GEM/2026/B/8125646-C1` (2 pp.).
- **Main Findings & Recommendations:**
  - Real-world corrigenda are frequently short delta PDFs ("Previous Clause -> Amendment Clause") rather than full revised tenders; BidLens must support both modes.
  - DoE manuals apply to Central Government/CPSEs (customizable per tender) and not automatically to states/local bodies/private buyers; outputs must remain decision-support only.
  - Recommended adding `supplier_role` (MSE trader exclusion caveat), `dpiit_startup`, and `mii_class` considerations to `CompanyProfile`, plus deterministic unit-normalization and quote-verification before `ProfileComparison`.
- **Files Changed:**
  - Created `docs/research/india-goods-tender-domain.md`
  - Updated `docs/WORKLOG.md`
- **Validation:** Verified all cited URLs, publication dates, page/section numbers, and real-world tender clauses directly against fetched files; reviewed `git diff` and scanned for secrets prior to commit.
- **Commit & Push:** Recorded on `main` (`docs(research): document Indian tender and corrigendum workflows`) and pushed to `https://github.com/Pranav-Mahesh-Palled/BidLens`.

## 2026-12-03 — Pre-Implementation Review & Locked MVP Specification

- **Scope:** Applied primary-source GFR 2017 (`updated up to 31.01.2026`) and 2024 Goods Manual corrections to `docs/research/india-goods-tender-domain.md`; locked `docs/spec.md` and `docs/architecture.md` for MVP implementation; verified `gemini-3.8-flash` on `https://ai.google.dev/gemini-api/docs/models`.
- **Files Changed:** `docs/research/india-goods-tender-domain.md`, `docs/spec.md`, `docs/architecture.md`, `docs/WORKLOG.md`.
- **Commit & Push:** Recorded on `main` (`docs: finalize BidLens MVP specification`) and pushed to `origin/main`.

## 2026-12-03 — Backend Implementation & Verification (`backend/`)

- **Scope:** Implemented stateless FastAPI backend (`GET /api/health`, `POST /api/analyze`), PDF validation/extraction (`pypdf` with temp-file `finally` cleanup), Google GenAI SDK structured output (`gemini-3.8-flash` default), 4-part evidence verification, deterministic `CompanyProfile` readiness matching, 9-category corrigendum change ledger, rate limiting, and 16 unit/integration tests.
- **Validation:** `16 passed in 0.61s` via `backend\.venv\Scripts\python.exe -m pytest -v`.
- **Commit & Push:** Recorded on `main` (`feat(backend): implement evidence-grounded tender analysis`) and pushed to `origin/main`.

## 2026-12-03 — Frontend Workbench Implementation (`frontend/`)

- **Scope:** Implemented React + TypeScript + Vite workbench with all 9 required views (Dashboard, Tender Upload, Company Profile with `localStorage`, Analysis Progress, Requirements, Corrigendum Change Ledger, Readiness Assessment, Evidence Audit, and Markdown/JSON/Print Report Export), plus synthetic demo preview.
- **Validation:** `npm test` (`4 passed` via Vitest) and `npm run build` (`tsc -b && vite build` clean).
- **Commit & Push:** Recorded on `main` (`feat(frontend): build tender readiness workbench`) and pushed to `origin/main`.

## 2026-12-03 — E2E Workflow Coverage, Deployment Prep & Local Startup Verification

- **Scope:** Added synthetic E2E workflow test (`backend/tests/test_e2e_workflow.py`), deployment configuration (`render.yaml`, `frontend/vercel.json`, `.env.example`, `backend/.env.example`, `frontend/.env.example`), and setup/deployment `README.md`.
- **Validation:**
  - `backend\.venv\Scripts\python.exe -m pytest -v`: `17 passed in 0.19s`
  - `frontend`: `npm test` (`4 passed in 2.21s`), `npm run build` (`tsc -b && vite build` clean)
  - Live local startup smoke test: `GET http://127.0.0.1:8000/api/health` -> `200`, `GET http://127.0.0.1:5173/` -> `200`.
  - Gemini model `gemini-3.8-flash` verified in official docs (`https://ai.google.dev/gemini-api/docs/models`); live Gemini API call not run because `GEMINI_API_KEY` is not set in local environment.
- **Commit & Push:** Recorded on `main` (`test: add tender analysis and workflow coverage`) and pushed to `origin/main`.

## 2026-12-03 — Pre-Deployment Code Review & Hardening

- **Issues Found:**
  1. `evidence_verification.py`: `verify_numeric_agreement` previously scaled raw numbers loosely, allowing `₹5 lakh` to match `₹5 crore` and ignoring currency mismatches or omitted units.
  2. `profile_matching.py`: `_compute_declared_turnover_inr` previously averaged all declared FYs without checking `relevant_period`, consecutive FY windows, or `average` vs. `each_year` vs. `any_single_year` basis, and silently dropped negative entries.
  3. `routes.py`: `await upload.read()` buffered entire uploads into memory before checking `max_upload_bytes`.
  4. `security.py` & `config.py`: Rate limiter ignored `X-Forwarded-For` behind reverse proxies, lacked stale-key pruning, and CORS included `localhost:5173` unconditionally.
  5. `App.tsx`: `PROGRESS_STEPS` used a simulated `setInterval` ticker that implied real backend step-by-step progress.
- **Corrective Changes:**
  - Rewrote `evidence_verification.py` with `Decimal` arithmetic and strict `(currency, unit, value)` binding; added 8 numeric/unit regression cases.
  - Rewrote turnover evaluation in `profile_matching.py` with strict FY window matching, `average`/`each_year`/`any_single_year` distinction, invalid/negative rejection, and 8 turnover regression cases.
  - Added bounded `64 KB` chunked `read_upload_bounded` + combined upload cap in `pdf_extraction.py` / `routes.py` and early-abort `413` tests.
  - Added `X-Forwarded-For` client IP resolution, stale-bucket pruning, `APP_ENV=production` CORS gating, and documented single-instance rate-limit scope.
  - Replaced simulated progress ticker in `App.tsx` with an honest elapsed-time status view; clarified `31.01.2026` GFR compilation cutoff in `docs/research/india-goods-tender-domain.md`.
- **Test Results:**
  - Backend: `28 passed in 0.21s` (`pytest -v`)
  - Frontend: `4 passed in 1.82s` (`vitest run`), `vite build` succeeded (`452ms`)
- **Files Modified:** `backend/app/services/evidence_verification.py`, `backend/app/services/profile_matching.py`, `backend/app/services/pdf_extraction.py`, `backend/app/api/routes.py`, `backend/app/core/config.py`, `backend/app/core/security.py`, `render.yaml`, `backend/tests/test_pdf_and_evidence.py`, `backend/tests/test_profile_matching.py`, `backend/tests/test_api.py`, `backend/tests/test_e2e_workflow.py`, `frontend/src/App.tsx`, `docs/research/india-goods-tender-domain.md`, `docs/WORKLOG.md`.
- **Commit & Push:** Recorded on `main` (`fix: harden numeric evidence, turnover matching, and upload bounds`) and pushed to `origin/main`.

## 2026-12-03 — Phase 4.2: Trusted Client IP Resolution & Ambiguous Monetary Verification

- **Issues Discovered (Phase 4.1 Audit):**
  1. `extract_client_ip` trusted the leftmost `X-Forwarded-For` entry, allowing per-IP rate-limit bypass on Render (which appends to `X-Forwarded-For`), and defaulted `trust_proxy_headers` to `True`.
  2. `ambiguous_monetary` in `verify_numeric_agreement` was populated but never checked, allowing quotations with multiple distinct monetary amounts to auto-verify.
  3. Five empty `__init__.py` files had LF/CRLF line-ending noise in the working tree.
- **Corrective Changes:**
  - `security.py`, `config.py`, `render.yaml`: Switched trusted proxy header resolution to `CF-Connecting-IP` (validated as a single IPv4/IPv6 via `ipaddress.ip_address`), rejected malformed/comma-separated headers, ignored untrusted `X-Forwarded-For`, defaulted `trust_proxy_headers=False` locally, and enabled `TRUST_PROXY_HEADERS=true` in `render.yaml` (documenting Render+Cloudflare single-instance assumptions).
  - `evidence_verification.py`: Enforced fail-closed `False` (`numeric_verified=False`, `manual_review_required=True`) whenever >1 distinct monetary amount appears in a quotation, while preserving equivalent restatements of the same amount.
  - Restored the 5 empty `__init__.py` files via `git checkout --`.
- **Test Cases & Results:**
  - Added `backend/tests/test_security.py` (6 tests: valid IPv4/IPv6 `CF-Connecting-IP`, malformed/comma-separated rejection, missing header/forged `X-Forwarded-For`, local `trust_proxy_headers=False`, rate-limit bypass prevention) and updated `test_api.py`.
  - Added 5-case ambiguous monetary regression test in `backend/tests/test_pdf_and_evidence.py`.
  - Backend: `35 passed in 0.21s` (`pytest -v`). Frontend: `4 passed in 2.09s` (`vitest run`), `vite build` succeeded (`428ms`).
- **Remaining Limitations:** Local unit tests do not prove Cloudflare's live production header behaviour; in-memory rate limiting remains per-worker/instance without Redis; live Gemini testing still awaits `GEMINI_API_KEY`.
- **Commits & Push:** `fix(security): validate trusted client IP resolution` and `fix(evidence): flag ambiguous monetary quotations` pushed to `origin/main`.

## 2026-12-03 — Live Gemini API & Real Tender Validation

- **SDK & Models Tested:** `google-genai==3.7.0`.
  - `gemini-3.8-flash` & `gemini-3.7-flash`: Returned live `503 UNAVAILABLE` (high demand) on smoke test.
  - `gemini-3.6-flash`: Smoke test succeeded (`49.059s`, `392` tokens), but returned `503 UNAVAILABLE` on the full 28 KB tender prompt.
  - `gemini-2.5-flash`: Returned `404 NOT_FOUND` for new users (with official message recommending `gemini-3.5-flash-lite`).
  - `gemini-3.5-flash-lite`: Completed live structured-output extraction on IIT Hyderabad `GEM/2026/B/8125646` (7 pp.) + `GEM/2026/B/8125646-C1` (2 pp.) in `4.102s`.
- **Validation Findings:**
  - `tender_metadata` and `CHG-01` (`TECHNICAL_CHANGED`) were extracted accurately, and `LLMExtractionResult` Pydantic validation passed.
  - Evidence verifier caught 3 bilingual/spacing quote mismatches (`REQ-01..03`), `Percentage(%) 5.00` prefix-unit syntax (`REQ-02`), missing currency token in GeM `EMD Amount 70000` cell (`REQ-01`), and `CHG-01` attributing a Corrigendum `Previous Clause` to original page 1—safely routing all items to `MANUAL_REVIEW_REQUIRED`.
- **Files Changed:** `backend/app/services/gemini_client.py` (explicit 503 message), `backend/tests/test_gemini_client.py` (5 error/timeout/malformed tests), `docs/research/live-gemini-validation.md`, `docs/WORKLOG.md`.
- **Test Results:** Backend `40 passed in 1.31s`; Frontend `4 passed in 1.84s`; `vite build` succeeded (`460ms`).
- **Commit & Push:** `test(ai): validate live Gemini tender analysis` pushed to `origin/main`.

## 2026-12-03 — Phase 6: Evidence Reliability, PDF Normalization & Extraction Benchmark

- **Model Config:** Updated default `GEMINI_MODEL` to `gemini-3.5-flash-lite` (verified live; preserves env override and fails explicitly on `503` without silent switching).
- **PDF Benchmark:** Benchmarked `pypdf` vs `pdfplumber` vs `PyMuPDF` on IIT Hyderabad `GEM/2026/B/8125646` + `C1`; retained `pypdf` (BSD-3-Clause, no new dependencies) and added separate `normalized_pages` with conservative NFC/whitespace/soft-hyphen normalization.
- **Evidence & Attribution:** Added `NumericVerificationStatus` (`VERIFIED`, `FAILED`, `NOT_APPLICABLE`, `MANUAL_REVIEW_REQUIRED`), prefix `(%)` support, and `original_clause_source` / `reproduced_in_amendment` attribution.
- **Live Benchmark Results (`gemini-3.5-flash-lite`):**
  - Improved extracted-text pipeline (`4.485s`): **6/6 (100%)** quote-verified, **2/4** numeric-verified (`2` `NOT_APPLICABLE`), `66.7%` recall (`6/9`), `100%` precision, `CHG-01` attributed to `amendment` (`reproduced_in_amendment=true`).
  - Optional Native PDF Files API experiment (`12.918s`, remote files deleted in `finally`): **9/9 (100%)** recall, **7/9 (77.8%)** quote-verified, kept experimental only.
- **Files Changed:** `backend/app/core/config.py`, `backend/app/services/pdf_extraction.py`, `backend/app/schemas/tender.py`, `backend/app/services/evidence_verification.py`, `backend/app/services/gemini_client.py`, `backend/app/api/routes.py`, `backend/.env.example`, `.env.example`, `render.yaml`, `README.md`, `backend/tests/test_pdf_and_evidence.py`, `docs/research/evidence-reliability-improvements.md`, `docs/WORKLOG.md`.

## 2026-12-03 — Release Readiness & Deployment Preparation

- **Documentation & Privacy Corrections:**
  - Updated `docs/research/evidence-reliability-improvements.md` to accurately describe Gemini Files API's 48-hour temporary storage lifetime, record the two public IIT Hyderabad PDFs uploaded (`files/6rvgdd2viac3`, `files/hcbgz0jlik2l`), and document verified deletion (`client.files.get` returned `403 PERMISSION_DENIED`).
  - Recorded **DoE OM No. F.2/22/2026-PPD dated 09/11/2026** (Abnormally Low Bids >30% below estimate) in `docs/research/india-goods-tender-domain.md` as a post-compilation policy update without expanding MVP scope.
  - Updated `README.md`, `frontend/src/App.tsx`, `docs/spec.md`, and `docs/architecture.md` to clarify Gemini API text transmission, incomplete-extraction cautions, and `gemini-3.5-flash-lite` default.
- **Deployment Tooling Check:**
  - `render` CLI not installed; `npx vercel whoami` returned `Logged out.`. Production Render and Vercel deployments are prepared (`render.yaml`, `frontend/vercel.json`) and awaiting authenticated account deployment.
- **Final Local Quality Check:**
  - Backend: `42 passed in 1.27s` (`pytest -v`).
  - Frontend: `4 passed in 1.50s` (`vitest run`), `vite build` succeeded (`366ms`).
  - Local startup smoke check: `GET http://127.0.0.1:8000/api/health` → `200` (`configured_model: "gemini-3.5-flash-lite"`, `gemini_configured: true`); `GET http://127.0.0.1:5173/` → `200`.
- **Commit & Push:** `chore(release): prepare BidLens public MVP deployment` pushed to `origin/main`.

## 2026-12-03 — Production Deployment Configuration Alignment

- **Verified:**
  - `backend/app/core/config.py`: `gemini_model` defaults to `gemini-3.5-flash-lite` with environment-variable overrides preserved.
  - `backend/.env`: `GEMINI_MODEL=gemini-3.5-flash-lite`, `GEMINI_API_KEY` set, and ignored by `.gitignore` (`git check-ignore -v backend/.env`).
  - `render.yaml`: Located at repository root, `rootDir: backend`, `GEMINI_API_KEY` and `FRONTEND_ORIGIN` configured with `sync: false`, `GEMINI_MODEL=gemini-3.5-flash-lite`.
- **Updated:** Clarified `README.md` deployment instructions so Render Blueprints keep the repository root (where `render.yaml` lives) and Vercel specifies `frontend`, `Vite`, `npm run build`, `dist`, and `VITE_API_BASE_URL` without `/api`.
- **Validation:** Backend `42 passed in 1.23s`; Frontend `4 passed in 1.55s`; `vite build` succeeded (`411ms`).
- **Commit & Push:** `chore(deploy): align production configuration` pushed to `origin/main`.

## 2026-12-03 — Render Free Compute Plan Configuration

- **Updated `render.yaml`:** Added `plan: free` under `bidlens-api` while preserving `rootDir: backend`, build/start commands, `/api/health`, and all environment variables (no paid-only features). Validated YAML structure with `yaml.safe_load`.
- **Updated `README.md`:** Documented Render Free instance spin-down behaviour (15 min inactivity, ~1 min cold-start wake-up, intended for testing/hobby projects).
- **Validation:** Backend `pytest -v` (`42 passed`), inspected complete `git diff`, committed `chore(render): explicitly select free backend instance`, and pushed to `origin/main`.

## 2026-12-07 — Gemini 503 & `gemini-4-hydrogen` Availability Investigation

- **Production Health:** `GET https://bidlens-api-4cpj.onrender.com/api/health` returned HTTP `200` (`configured_model: "gemini-3.5-flash-lite"`, `gemini_configured: true`). Render dashboard logs could not be inspected (`render` CLI absent, Chrome `DevToolsActivePort` unavailable).
- **`gemini-4-hydrogen` Live Test (`2026-12-07T15:13:27Z`):** `https://ai.google.dev/gemini-api/docs/models/gemini-4-hydrogen` returned HTTP `200`, but live `generate_content` with `google-genai==3.7.0` returned **`503 UNAVAILABLE`** after `8.282s`. Single-page extraction test skipped per protocol.
- **Retry Findings:** `genai.Client()` defaults to `retry_options=None` (`stop_after_attempt(1)` — no retries), and SDK `HttpRetryOptions` does not honor `Retry-After`. Recommended bounded 3-attempt exponential backoff with jitter + `Retry-After` for `503` without silent model switching.
- **Recommendation:** Keep production `GEMINI_MODEL=gemini-3.5-flash-lite`; do not switch to `gemini-4-hydrogen`.
- **Files Changed:** `docs/research/gemini-availability-investigation.md`, `docs/WORKLOG.md` (no source/model config modified).

## 2026-12-07 — Bounded Retry Handling for Transient Gemini Failures

- **Retry Policy (`backend/app/services/gemini_client.py`):**
  - Implemented bounded retries (`max_attempts = 3`) with exponential backoff + random jitter (`base_delay_seconds = 1.0`, `max_retry_wait_seconds = 15.0`) and `Retry-After` header support (both numeric seconds and HTTP-date).
  - Retries **only** HTTP `503` (`UNAVAILABLE`) and transient HTTP `429` errors; never retries `400`, `401`/`403`, `404`, permanent quota exhaustion, or Pydantic `ValidationError`; propagates `asyncio.CancelledError` and enforces `request_timeout_seconds` across all attempts; never silently switches models (`GEMINI_MODEL=gemini-3.5-flash-lite` preserved).
- **Error Classifications (`backend/app/core/errors.py`, `frontend/src/services/api.ts`):**
  - Preserved `503` status on `UpstreamAIError(status_code=503, code="upstream_ai_unavailable")` with user-facing message `"Gemini is temporarily unavailable (503). Your documents have not been analysed. Please try again later."` and distinguished `429` permanent quota vs. transient rate limit.
- **Tests & Results:**
  - Added 11+ deterministic retry/backoff/Retry-After/cancellation/timeout tests in `backend/tests/test_gemini_client.py` using injected `sleep_fn` and `jitter_fn`.
  - Backend: `50 passed in 1.50s` (`pytest -v`); Frontend: `4 passed in 2.93s` (`vitest run`); `vite build` succeeded (`663ms`).
- **Commit & Push:** `fix(ai): add bounded retries for transient Gemini failures` pushed to `origin/main` (unrelated `docs/Testing Documents/` preserved untouched).

## 2026-12-07 — Public Demonstration Video Cleanup & Publication

- **Source Video (Preserved Unchanged):** `Video Demonstration/BidLens ScreenCast.mp4` (`24,588,922` bytes, `505.63s`, `1918x1020`, `30 fps`, SHA-256 `F8E2E1A4C43546453E132012C2305B6564CDF816A5136A86AA66395B9F98DFE5`).
- **Sanitized Public Video (`docs/demo/BidLens-Demonstration.mp4`):**
  - Removed the `07:00–07:06` (`420s–426s`) segment where `backend/.env` (`GEMINI_API_KEY`) was briefly visible in the IDE window, and joined the remaining segments cleanly with `ffmpeg` (`libx264` CRF 23, `aac` 128 kbps, `+faststart`).
  - Verified splice transition frames (`00:06:59`–`00:07:02`) confirm zero exposed credentials.
  - **Published Specs:** `499.633333s` (`08:19.63`), `1918x1020`, `30 fps`, `h264` + `aac` (`48000 Hz`, stereo), `29,731,786` bytes (`28.35 MiB`), SHA-256 `474A196744EB3846AFE3F37BF701B27C5F7260B775BF5E2AECF2820A861A5562`.
- **Documentation & Links:**
  - Added `## BidLens Live Demo` to `README.md` with the live Vercel URL, GitHub-hosted video link (`docs/demo/BidLens-Demonstration.mp4`), walkthrough summary, and a `TODO` placeholder for the Google Drive sharing URL.
- **Files Changed:** `README.md`, `docs/WORKLOG.md`, `docs/demo/BidLens-Demonstration.mp4` (unrelated `Video Demonstration/` and `docs/Testing Documents/` preserved untouched).
- **Commit & Push:** `docs: publish BidLens demonstration video` pushed to `origin/main`.

## 2026-12-07 — Google Drive Demonstration Link Update

- **Updated `README.md` (`## BidLens Live Demo`):** Replaced the `TODO` placeholder with the public Google Drive demonstration video link while preserving the Live Application and GitHub-hosted video links:
  - **Live Application:** `https://bid-lens-cy25w44sn-nxt-wave-academy.vercel.app/`
  - **Demonstration Video (GitHub):** `https://github.com/Pranav-Mahesh-Palled/BidLens/blob/main/docs/demo/BidLens-Demonstration.mp4`
  - **Google Drive Demonstration:** `https://drive.google.com/file/d/1p_HLGHi55R3juKLTHASIJbg_jSRk6zFp/view?usp=sharing`
- **Files Changed:** `README.md`, `docs/WORKLOG.md` (no application code modified; unrelated `Video Demonstration/` and `docs/Testing Documents/` preserved untouched).
- **Commit & Push:** `docs: add Google Drive demonstration link` pushed to `origin/main`.
