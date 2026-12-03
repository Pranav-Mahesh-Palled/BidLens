# Live Gemini API Validation Report

**Project:** BidLens  
**Date:** 2026-12-03  
**Repository:** `https://github.com/Pranav-Mahesh-Palled/BidLens`

---

## 1. Model and SDK Details

- **SDK:** `google-genai` version `3.7.0` (verified in `backend/.venv`).
- **Configured Default Model (`backend/app/core/config.py`):** `gemini-3.8-flash`.
- **Available Flash Models Observed via `client.models.list()` (live authenticated call):**
  - `models/gemini-2.5-flash`, `models/gemini-2.5-flash-lite`, `models/gemini-2.5-flash-image`, `models/gemini-3.1-flash-lite`, `models/gemini-3.5-flash`, `models/gemini-3.5-flash-lite`, `models/gemini-3.6-flash`, `models/gemini-3.7-flash`, `models/gemini-3.8-flash`.
- **API Key Status:** Configured in `backend/.env` (verified ignored by `.gitignore` via `git check-ignore -v backend/.env`). Key value is never printed, logged, or committed.

---

## 2. API Smoke-Test Results (Live Calls)

| Model ID Tested | Request Type | HTTP / SDK Outcome | Latency | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `gemini-3.8-flash` | Minimal Pydantic `SmokeSchema` | **`503 UNAVAILABLE`** (`ServerError`) | — | High demand spike (`"This model is currently experiencing high demand..."`). Confirms endpoint & auth are valid, but model was temporarily overloaded during test window. |
| `gemini-3.7-flash` | Minimal Pydantic `SmokeSchema` | **`503 UNAVAILABLE`** (`ServerError`) | — | Same temporary high-demand 503 response. |
| `gemini-3.6-flash` | Minimal Pydantic `SmokeSchema` | **`200 OK` / Structured Output Succeeded** | `49.059s` | Parsed `{'status': 'ok', 'item': 'smoke-test'}`, `total_tokens: 392`. High latency (~49s) observed. |
| `gemini-3.6-flash` | Full IIT Hyderabad tender + corrigendum | **`503 UNAVAILABLE`** (`ServerError`) | — | Overloaded on full 28 KB prompt. |
| `gemini-2.5-flash` | Full IIT Hyderabad tender + corrigendum | **`404 NOT_FOUND`** (`ClientError`) | — | API error explicitly stated: *"This model models/gemini-2.5-flash is no longer available to new users. Please update your code to use models/gemini-3.5-flash-lite."* |
| `gemini-3.5-flash-lite` | Full IIT Hyderabad tender + corrigendum | **`200 OK` / Structured Output Succeeded** | **`4.102s`** | Completed `LLMExtractionResult` Pydantic validation cleanly on real 7-page + 2-page PDFs. |

---

## 3. Test Document References (Public Government Procurement PDFs)

- **Procuring Organisation:** Indian Institute of Technology (IIT) Hyderabad (`https://iith.ac.in/tenders/`).
- **Original Tender:** `GEM/2026/B/8125646` — *GPU Server with RTX PRO 6000 Blackwell graphic card* (`GeM-Bidding-9995138 (1).pdf`, 7 pages, `21,813` extracted characters via `pypdf`).
- **Corrigendum:** `GEM/2026/B/8125646-C1` (`GeM-Bidding-Corr-9995138-1.pdf`, 2 pages, `6,385` extracted characters via `pypdf`).
- **Storage Hygiene:** Downloaded to temporary scratch storage outside the Git repository; not committed.

---

## 4. Extracted Requirements (`gemini-3.5-flash-lite`, Live Result)

- **`tender_metadata` (Accurate):**
  - `tender_reference`: `GEM/2026/B/8125646`
  - `tender_title`: `GPU Server with RTX PRO 6000 Blackwell graphic card`
  - `procuring_entity`: `Indian Institute Of Technology (IIT) Hyderabad`
  - `submission_deadline`: `28-10-2026 11:00:00`
  - `deadline_extension_type`: `auto_extension`
  - `emd_summary`: `EMD Amount: 70000 INR`
  - `performance_security_summary`: `ePBG Percentage(%) 5.00, Duration of ePBG required (Months): 38`
- **Requirements Extracted (`3` items):**
  1. `REQ-01` (`emd_security`): EMD `70000` (`INR`, `unit: null`, `page_number: 2`).
  2. `REQ-02` (`performance_security`): ePBG `5.00` (`unit: "%"`, `relevant_period: "38 Months"`, `page_number: 2`).
  3. `REQ-03` (`documentation`): `Certificate (Requested in ATC), OEM Authorization Certificate` (`comparison_field: "document"`, `page_number: 1`).

---

## 5. Verified Evidence Results

- **Backend Verifier Outcome:** `quote_verified = 0/3`, `numeric_verified = 1/3` (only `REQ-03` had `numeric_verified = true` because it is non-numeric; `REQ-01` and `REQ-02` had `numeric_verified = false`).
- **Safeguard Worked as Designed:** Because all 3 requirements failed strict verbatim quote/numeric verification, BidLens forced `manual_review_required = true` on every requirement and refused to auto-pass any profile check.

---

## 6. Incorrect, Incomplete, or Unverified Extractions (Root-Cause Analysis)

1. **Bilingual Devanagari Font Noise (`REQ-01`, `REQ-02`, `REQ-03`):** `pypdf` extracts GeM's bilingual Hindi+English headers with broken glyph spacing (e.g., `ईएमड   ववरण`, `व>ेता`). `gemini-3.5-flash-lite` cleaned or altered spacing in the Hindi prefix (`"ईएमड रािश"` vs. extracted spaces, or duplicated `"व>ेता"`), causing strict substring `quote_verified` to return `false`.
2. **Table Cell Without Currency Token (`REQ-01`):** The GeM PDF table cell reads `EMD Amount 70000` without `INR` or `₹`. Our strict `verify_numeric_agreement` rejected `70000` when `currency="INR"` and `unit=None` because no currency token appeared in the quote.
3. **Prefix Unit `Percentage(%) 5.00` (`REQ-02`):** The GeM cell writes `(%)` *before* `5.00`, whereas our regex checks `%` *after* the number (`5.00%`), causing `numeric_verified = false`.
4. **Omitted Clauses (`gemini-3.5-flash-lite`):** The lite model extracted only 3 requirements, omitting **MSE/Startup Experience & Turnover Relaxations** (pp. 1, 4), **PPP-MII Class-I/II restriction** (pp. 3–4), **Bid Offer Validity 90 Days** (p. 1), and **Rule 144(xi) Land-Border Clause 26** (p. 7).

---

## 7. Corrigendum Analysis (`GEM/2026/B/8125646-C1`)

- Extracted `CHG-01` (`TECHNICAL_CHANGED`): *"Technical Specification Point 7 Memory Configuration modified"* (64GB module + 24 DIMMs leftover -> `2 x 64GB modules`, `5600 MHz or higher`).
- **Two Real Verifier Catches:**
  1. `gemini-3.5-flash-lite` cited `original_evidence.page_number = 1` of `GeM-Bidding-9995138 (1).pdf` for `original_quote` — **which is false**! That `Previous Clause` text lives inside the *corrigendum* PDF (and the unattached spec PDF `GeM-Bidding-9995138ts.pdf`), NOT page 1 of `GeM-Bidding-9995138 (1).pdf`. The backend verifier caught this (`original_evidence.quote_verified = false`).
  2. In `amended_quote`, `pypdf` split words across line wraps (`GPU ser\nver`, `EC\nC`), while the model shifted a space (`GPU ser ver`, `EC C`), causing `amendment_evidence.quote_verified = false` and forcing `manual_review_required = true`.

---

## 8. Readiness Results (Synthetic Fictional Profiles)

Tested against **two clearly labeled fictional supplier profiles**:
- **Profile A (Fictional Manufacturer, ₹80L/₹95L FY23-24/24-25, Udyam Small, GST True, 4 yrs exp):** All 3 extracted requirements resulted in `MANUAL_REVIEW_REQUIRED` (no false `MEETS_DECLARED_PROFILE` verdicts because quotes were unverified). Action checklist prioritized `CHG-01` (`HIGH`) and manual review of `REQ-01..03` (`MEDIUM`).
- **Profile B (Fictional Trader, Udyam Micro, 0 turnover declared, 1 yr exp, GST False):** All 3 extracted requirements resulted in `MANUAL_REVIEW_REQUIRED`; zero legal eligibility verdicts were issued.

---

## 9. Latency, Usage, and Error-Path Verification

- **Live Latency:** `gemini-3.6-flash` smoke test took `49.059s` (`392` total tokens); `gemini-3.5-flash-lite` full tender extraction took `4.102s`.
- **Mocked Error & Resource Tests (`backend/tests/test_gemini_client.py`):** Verified `429` (`RateLimitError`), `503` (`UpstreamAIError` with explicit 503 overload message), `asyncio.TimeoutError` (`AnalysisTimeoutError` 504), invalid JSON (`UpstreamAIError`), and missing `GEMINI_API_KEY` (`UpstreamAIError`).

---

## 10. Known Limitations

1. `gemini-3.8-flash` and `gemini-3.7-flash` both returned live `503 UNAVAILABLE` during this validation window; `gemini-2.5-flash` returned `404 NOT_FOUND` for new users; `gemini-3.5-flash-lite` succeeded reliably in `4.102s` but with lower recall (3 requirements) than larger Flash models.
2. `pypdf` splits wrapped table words (`se rver`, `EC C`) and produces noisy Devanagari glyphs on bilingual GeM PDFs, reducing exact substring `quote_verified` hit rates unless prompts instruct quoting only the clean English text segment.
3. External GeM specification attachments (`GeM-Bidding-9995138ts.pdf`) are not automatically fetched when only the main Bid PDF + Corrigendum PDF are uploaded.

---

## 11. Recommended Corrections (For Next Iteration)

1. Set default `GEMINI_MODEL` or fallback guidance in `README.md`/`.env.example` noting `gemini-3.5-flash-lite` as a low-latency fallback when `gemini-3.8-flash` returns `503 UNAVAILABLE`, and consider `REQUEST_TIMEOUT_SECONDS=90` for heavier models.
2. Instruct the extraction prompt to quote **only the English portion** of bilingual GeM rows (avoiding garbled Devanagari prefixes) and to cite `amendment` for `Previous Clause` blocks that only appear in a delta corrigendum.
3. Support prefix-unit syntax like `Percentage(%) 5.00` in `verify_numeric_agreement`.
