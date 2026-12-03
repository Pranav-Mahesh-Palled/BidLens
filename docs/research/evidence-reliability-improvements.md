# Evidence Reliability, PDF Normalization, and Extraction Completeness Report

**Project:** BidLens  
**Date:** 2026-12-03  
**Repository:** `https://github.com/Pranav-Mahesh-Palled/BidLens`

---

## 1. Model Configuration

- **Default Model Updated:** Changed default `GEMINI_MODEL` from `gemini-3.8-flash` (which returned `503 UNAVAILABLE` during live validation) to **`gemini-3.5-flash-lite`** in `backend/app/core/config.py`, `backend/.env.example`, `.env.example`, `render.yaml`, `README.md`, and `backend/.env` (preserving `GEMINI_MODEL` as an environment override).
- **Failure Policy:** BidLens does **not** silently switch models after a `503 UNAVAILABLE`; it raises `UpstreamAIError` (HTTP `502` with explicit `503 UNAVAILABLE` message) and records `model_used` in every `AnalysisResponse`.

---

## 2. PDF Extraction Benchmark (`pypdf` vs. `pdfplumber` vs. `PyMuPDF`)

Evaluated on the public IIT Hyderabad GeM tender (`GeM-Bidding-9995138 (1).pdf`, 7 pp.) and corrigendum (`GeM-Bidding-Corr-9995138-1.pdf`, 2 pp.):

| Engine | Licence | Corrigendum `Point 7` Cell Wrapping | Bilingual / Bold Hindi Output | Decision |
| :--- | :--- | :--- | :--- | :--- |
| **`pypdf` (default)** | BSD-3-Clause | Splits `The GPU se\nrver`, `128GB E\nCC` (from PDF cell wrap) | Duplicates fake-bold Hindi glyphs (`बडबड`), clean English | **Retained** (already installed, permissive licence, Render-safe) |
| `pypdf` (`layout` mode) | BSD-3-Clause | Interleaves left/right columns on same line | Breaks column reading order | Rejected |
| `pdfplumber` | MIT | Interleaves left/right columns (`GPU se` / `GPU ser`) | Emits `(cid:...)` literals + duplicated bold Hindi | Rejected |
| `PyMuPDF` (`pymupdf`) | **AGPL-3.0** | Identical split (`The GPU se\nrver`, `128GB E\nCC`) | Deduplicates Hindi bold, ~19 MB native dependency | Rejected (AGPL-3.0 + no English wrapping improvement) |

**Conservative Normalization Added (`backend/app/services/pdf_extraction.py`):**  
`ExtractedPDF` now stores both raw `pages` and `normalized_pages` (`conservative_normalize_text`: Unicode NFC, `\u00ad` soft-hyphen removal, `\u00a0` NBSP -> space, ASCII control-char stripping, typographic quote/dash normalization, whitespace collapse). No aggressive fuzzy matching is used.

---

## 3. Numeric Verification & Quote Attribution Improvements

- **Explicit `NumericVerificationStatus` (`VERIFIED`, `FAILED`, `NOT_APPLICABLE`, `MANUAL_REVIEW_REQUIRED`):** Non-numeric requirements now report `NOT_APPLICABLE` instead of inflating numeric verification metrics (`EvidenceSummary` tracks `numeric_applicable_requirements` and `numeric_verified_requirements` separately).
- **Prefix Unit `(%)` Support:** `verify_numeric_status` now matches `(%) 5.00` (e.g., `ePBG Percentage(%) 5.00`) while continuing to reject currency mismatches, omitted units, and multi-amount ambiguity without inferring `INR`.
- **Corrigendum Source Attribution (`original_clause_source` & `reproduced_in_amendment`):** Added `original_clause_source` (`ORIGINAL_TENDER` | `AMENDMENT`) on `LLMExtractedChange` and `reproduced_in_amendment: bool` on `SourceEvidence`. When a delta corrigendum reproduces `Previous Clause` inside the corrigendum PDF itself, BidLens verifies it against `amendment_pdf` and labels it explicitly as reproduced in the corrigendum rather than falsely claiming it came from `original_tender.pdf`.

---

## 4. Extraction Completeness Benchmark (IIT Hyderabad `GEM/2026/B/8125646` + `C1`)

**Manually Verified Reference Set (9 Requirements + 1 Change = 10 items):**
1. Bid End Date/Time (`28-10-2026 11:00:00`, p. 1)
2. Bid Offer Validity (`90 Days`, p. 1)
3. MSE Relaxation (`Yes | Complete`, pp. 1, 4)
4. Startup Relaxation (`Yes | Complete`, pp. 1, 4)
5. Required Seller Documents (`Certificate (Requested in ATC), OEM Authorization Certificate`, p. 1)
6. EMD Amount (`70000`, p. 2; MSE manufacturer exemption / trader exclusion, p. 3)
7. ePBG / Performance Security (`5.00%`, `38 Months`, pp. 2–3)
8. PPP-MII Class-I/II Local Supplier Restriction (`50% / 20%`, pp. 3–5)
9. Rule 144(xi) Land-Border Restriction (p. 7)
10. Corrigendum `CHG-01`: Point 7 Memory Configuration (`2 x 64GB modules`, `5600 MHz or higher`, Corrigendum p. 1)

**Before vs. After & Native PDF Comparison (`gemini-3.5-flash-lite`):**

| Pipeline Variant | Latency | Req Precision | Req Recall | Quote Verified | Numeric Verified | Change Recall / Quote Verified |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Baseline Text (Phase 5)** | `4.102s` | `3/3 (100%)` | `3/9 (33.3%)` | `0/3 (0%)` | `0/2` (`1` N/A) | `1/1` / `0/1` |
| **Improved Text (Phase 6)** | `4.485s` | `6/6 (100%)` | `6/9 (66.7%)` | **`6/6 (100%)`** | `2/4 (50%)` (`2` N/A) | `1/1` (`reproduced_in_amendment=true`) / `0/1` |
| **Native PDF (Files API)** | `12.918s` | `9/9 (100%)` | **`9/9 (100%)`** | `7/9 (77.8%)` | `1/4 (25%)` (`5` N/A) | `1/1` / `0/1` |

*(Note on Native PDF Files API Experiment: Only the two public IIT Hyderabad government PDFs were uploaded — `GeM-Bidding-9995138 (1).pdf` as `files/6rvgdd2viac3` and `GeM-Bidding-Corr-9995138-1.pdf` as `files/hcbgz0jlik2l`. Google Gemini Files API uploads are stored temporarily by Google for up to 48 hours and support explicit deletion. Both remote files were explicitly deleted via `client.files.delete` in `finally`, and subsequent `client.files.get` calls returned `403 PERMISSION_DENIED`, confirming they are no longer accessible. Provider-side retention/logging remains governed by Google's API terms. Native PDF input was kept experimental and not integrated into production so extracted-text evidence controls remain mandatory and extra upload latency/failure modes are avoided.)*

---

## 5. Remaining Failures & Known Limitations

1. **Mid-word line wraps in GeM PDF tables:** `The GPU se\nrver` in `tender_corr.pdf` causes `CHG-01` verbatim quote checks to fail when the model outputs `"server"`; BidLens conservatively keeps `manual_review_required = true`.
2. **Table-header prefix units / absent currency:** `Duration of ePBG required (Months). 38` (`FAILED` because `(Months).` precedes `38`) and `EMD Amount 70000` (`MANUAL_REVIEW_REQUIRED` because no `INR`/`₹` token is in the cell) stay in manual review by design.
3. **Recall on `gemini-3.5-flash-lite` text mode:** Missed 3 of 9 reference items (Bid Offer Validity, MSE/Startup relaxations, Land-Border Clause 26) in single-pass text mode.
