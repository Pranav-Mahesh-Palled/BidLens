# SimpleFileTools PDF Compare — Product & Workflow Investigation

**Reference Application:** `https://www.simplefiletools.com/`  
**Investigation Date:** 2026-12-02 (Validated 2026-12-03)  
**Project:** BidLens (`D:\PROJECTS\BidLens`)  
**Methodology:** UI, accessibility, DOM, and network workflow reverse engineering using REA (`rea-agents@7.0.0`) `capture_browser_scenario` (Microsoft Edge `158.0.4370.45` in isolated temporary profile launch mode) and `inspect_analysis_view`.

> **Epistemic Classification Used in This Report:**
> - **Directly Observed Behaviour:** UI states, interactions, accessibility trees, DOM content, and network transactions directly witnessed during live REA browser scenarios.
> - **Public Documentation / Product Claims:** Capabilities, limits, pricing, and API contracts stated on `/`, `/api`, `/pricing`, or in `FAQPage` JSON-LD, not all of which were executed end-to-end.
> - **Reasonable Interpretations:** Analytical conclusions drawn directly from observed UI/API structure.
> - **Unverified Assumptions:** Hypotheses about unexecuted backend or UI behaviour.

---

## 1. Application Overview & Purpose

### Directly Observed Behaviour
- The homepage (`https://www.simplefiletools.com/`) presents an immediate, unauthenticated PDF comparison workbench above the fold under the title **"SimpleFileTools PDF Compare"** and heading **"Compare two PDFs and see every change"**.
- The page provides navigation to `/#compare`, `/industries`, `/api`, `/pricing`, `/blog`, `/login`, and `/contact?topic=demo`.

### Public Documentation / Product Claims
- **Application Purpose:** Compare two versions of a PDF (`Older version` baseline vs. `Newer version` revision) to detect character-level text differences, moved paragraphs, formatting changes, and whitespace changes, producing a redlined PDF, a synced side-by-side HTML view, and a structured change list with page numbers.
- **Target Audience & Verticals:** Marketed to individuals (leases, loan offers, insurance policies, job offers), students/researchers, freelancers/SMBs, legal/finance/compliance teams, developers (REST API), and enterprises. Lists 13 industry verticals, including **Procurement** (tenders, RFQs, corrigenda, bid documents, purchase contracts) and **Construction & Engineering** (specifications, BOQs, tender documents, method statements).
- **Engine Origin & Philosophy:** Homepage copy states the engine was built for FDA drug-label surveillance and uses a **rules-based, deterministic** diff rather than an LLM/model-based diff.
- **Data Handling Claims:** Homepage and FAQ state *"Files never stored"* and *"Files are processed in memory for the duration of the request and discarded when the response is sent"*, with processing in Asia Pacific (Mumbai) or in a customer's VPC/on-premises environment.

---

## 2. Observed User Journey

### Directly Observed Behaviour
1. **Landing on Homepage (`/`):** The comparison workbench renders immediately above the fold with no login wall or blocking modal (`ev_dec2c21c5b596f271d5d22a02e47a2089853c2438aaafb274e6edd07b12de364`).
2. **Step 1 — Document Selection:** Two upload buttons are presented: `Older version` and `Newer version` (`Drop the original PDF here or click to browse` / `Drop the revised PDF here or click to browse`). `Compare documents` is initially `[disabled]`.
3. **Step 2 — Output Mode Selection:** Two radio buttons are presented: `Side by side` (`[checked]` by default) and `Redline PDF` (toggled and verified in `ev_fec434e525d972daee6a66e78813981154caee3522b60108bfd043f37ab68988`).
4. **Sample-Contract Trigger:** Clicking **`Try with sample contracts`** fetches `/samples/agreement-v1.pdf` and `/samples/agreement-v2.pdf` (`200 OK`), updates both dropzones to `"Ready Click or drop to replace agreement-v1.pdf · 0.01 MB"` and `"agreement-v2.pdf · 0.01 MB"`, and **automatically initiates** the comparison request without a second click (`ev_f5ad6a0e2d3cd4b5d0a3258e1196b05ee2538ea78b99a9af8abf9e0612b3b1e0`).
5. **Processing State:** `Compare documents` remains `[disabled]` and status text `"Comparing… this usually takes a few seconds."` appears (`ev_f5ad6a0e2d3cd4b5d0a3258e1196b05ee2538ea78b99a9af8abf9e0612b3b1e0`).
6. **Failure / Timeout State:** After `POST https://api.simplefiletools.com/api/v1/compare` timed out (`net::ERR_CONNECTION_TIMED_OUT`), `Compare documents` re-enabled and an accessible `alert` appeared: `"Could not reach the comparison service. Check your connection and try again."` (`ev_02301dfb938d3a1d617944ceaef10fe361def8dc7402a69ce486128d191b5ed8`).

---

## 3. UI and Interaction Analysis

### Directly Observed Behaviour
- **Top Navigation (`banner` / `navigation`):** Brand link `SimpleFileTools PDF Compare` (`/`), `Compare` (`/#compare`), `Industries` (`/industries`), `API` (`/api`), `Pricing` (`/pricing`), `Blog` (`/blog`), `Sign in` (`/login`), and `Book a demo` (`/contact?topic=demo`).
- **Hero & Trust Bar:** H1 `"Compare two PDFs and see every change"`, eyebrow, and 4 trust badges (`Free, no sign-up up to 30 pages`, `Works in any browser, on any device`, `Character-level diff`, `Files never stored`).
- **Workbench Controls:**
  - Numbered 2-step progressive disclosure (`1 Select the two PDFs to compare` -> `2 Choose how to view the changes`).
  - Dual dropzone buttons whose accessible names dynamically reflect file readiness and size (`0.01 MB`).
  - Primary submit button (`Compare documents`) + secondary sample trigger (`Try with sample contracts`).
  - Constraint microcopy: `"PDF only · up to 20 MB per file · 30 pages without an account · plans for larger documents and volume"`.
- **Below-the-Fold Sections:** Feature Grid (6 cards), User Personas (6 cards), Industry Use Cases (13 linked cards), REST API preview (`curl` + JSON snippet), Security & Data Handling (3 cards), Blog (3 guides), FAQ Accordion (9 `<group>` items), Bottom CTA, and 3-column Footer.

### Reasonable Interpretations
- Placing the interactive workbench above the fold and providing a one-click sample trigger minimizes time-to-first-action for unauthenticated visitors.
- Numbered steps and inline mode subtitles clarify expected output before submission.

---

## 4. Document Upload Workflow & Available Comparison Modes

### Directly Observed Behaviour
- **Upload Slots:** Two explicit slots (`Older version` and `Newer version`). Clicking `Try with sample contracts` populates both slots with `agreement-v1.pdf` and `agreement-v2.pdf` fetched from `https://www.simplefiletools.com/samples/`.
- **Available Comparison Modes (Web UI):**
  1. **`Side by side`** *(default, checked)*: *"Both documents, highlights synced page to page"*.
  2. **`Redline PDF`**: *"The new document marked up with insertions and deletions"*.

### Public Documentation / Product Claims
- **File Constraints (`/`, `/api`):** PDF only; up to 20 MB per file (25 MB combined); up to 30 pages anonymously, 100 pages signed-in, 300+ pages via API key.
- **Comparison Pipeline (`FAQPage` JSON-LD in `ev_ec5952b0d518658a595d8f546afabb0fa7db9170c09e95befa990b6547b3e434`):** Extracts text with position and style, removes repeating headers/footers, aligns paragraphs between documents, and compares aligned text character-by-character.
- **Scanned PDFs (`FAQPage` JSON-LD):** Requires an existing OCR text layer; pure image scans without a text layer are not supported. When an OCR layer is detected, formatting differences are ranked low.

---

## 5. API Request and Response Information

### Public Documentation / Product Claims (Observed on `/api` in `ev_fec434e525d972daee6a66e78813981154caee3522b60108bfd043f37ab68988`)
- **Base URL:** `https://api.simplefiletools.com`
- **Health Endpoint:** `GET /api/v1/health` -> `{"success": true, "service": "pdf-compare", "engine": "pdfdiff"}`
- **Compare Endpoint:** `POST /api/v1/compare` (`Content-Type: multipart/form-data`)
  - **Authentication:** `X-API-Key: sk_live_…` (enterprise keys) or bearer token (signed-in web users); anonymous demo calls are limited to 30 pages/doc and 20 calls/day per IP.
  - **Request Fields:** `old` (file, required), `new` (file, required), `output` (`all` default | `json` | `html` | `pdf`), `old_name` (string, optional), `new_name` (string, optional).
  - **Documented Response JSON:**
    - `success` (boolean), `summary` (`insertions`, `deletions`, `formatting`), `pages` (`old`, `new`), `degenerate` (boolean), `ocr_source` (boolean), `elapsed_ms` (number).
    - `changes[]`: `id`, `kind` (`inserted` | `deleted` | `replaced` | `moved` | `formatting`), `level` (`substantive` | `formatting` | `whitespace`), `ins`, `del`, `old` / `new` (trimmed to 280 characters), `page`, `old_page`, `new_page` (1-based).
    - `redline_pdf`: Base64-encoded marked-up PDF (when `output=all` or `pdf`).
    - `html`: Base64-encoded standalone side-by-side HTML with inlined page images (when `output=all` or `html`).
  - **Documented Limits & Errors:** 120-second request timeout; HTTP `400` (missing/unreadable/password-protected PDF), `401` (invalid key/expired token), `409` (plan quota exhausted, includes `upgrade_url`), `413` (size/page limit exceeded), `429` (anonymous rate limit), `500` (comparison failed).

---

## 6. Pricing and Feature Information

### Public Documentation / Product Claims (Observed on `/pricing` in `ev_4a28f9b275793dddd8c5be963aeea2f61a2f41b637137302c008c606992176fe`)
- **Free (`\$0`, no card required):**
  - Anonymous: up to 30 pages/document (20 calls/day/IP per `/api`).
  - Free account: 5 comparisons/month, up to 100 pages/document.
  - Listed features: Side-by-side view with synced scrolling, Redline PDF download, Change list with page numbers.
- **Business (`\$29` per 30 days, one-time / non-auto-renewing, charged as `₹2,499`):**
  - 500 comparisons per 30 days, up to 100 pages/document.
  - Adds: Change list export as HTML, priority processing, email support.
- **Enterprise (Custom annual pricing):**
  - REST API with keys/rotation/usage reporting, up to 300 pages/document (larger on request), unlimited web users, VPC/on-premises private deployment, SLA, security questionnaire & DPA, custom output formats/integrations.

---

## 7. Network Observations and Errors

### Directly Observed Behaviour
- **Static & Sample Assets (`200 OK`):**
  - `GET https://www.simplefiletools.com/` (`200`), `/site.css` (`200`), `/components/auth.js` (`200`), `/site.js` (`200`), `/compare.js` (`200`), `/logo.svg?v=2` (`200`), `/favicon.ico?v=2` (`200`).
  - `GET https://www.simplefiletools.com/samples/agreement-v1.pdf` (`200`, `324.285 ms` in `ev_f5ad6a0e2d3cd4b5d0a3258e1196b05ee2538ea78b99a9af8abf9e0612b3b1e0`).
  - `GET https://www.simplefiletools.com/samples/agreement-v2.pdf` (`200`, `318.826 ms` in `ev_f5ad6a0e2d3cd4b5d0a3258e1196b05ee2538ea78b99a9af8abf9e0612b3b1e0`).
- **Comparison API Call (`request-failed`):**
  - `POST https://api.simplefiletools.com/api/v1/compare` was initiated on step 3 after sample PDFs loaded (`ev_f5ad6a0e2d3cd4b5d0a3258e1196b05ee2538ea78b99a9af8abf9e0612b3b1e0`), remained unfinished at 12 seconds, and failed with **`net::ERR_CONNECTION_TIMED_OUT`** within the 30-second observation window (`ev_02301dfb938d3a1d617944ceaef10fe361def8dc7402a69ce486128d191b5ed8`, detailed in `ev_e47d0a9e8571b1d3cc58b82e13fb01a76ee11a6406e79dae9d47a94e456ef813`).
- **UI Error Handling:**
  - The frontend did not crash; it re-enabled `Compare documents` and rendered an accessible `alert`: `"Could not reach the comparison service. Check your connection and try again."`

---

## 8. Evidence References

| Parent Evidence ID | View / Summary Evidence ID | Operation & Scope | Key Verified Facts |
| :--- | :--- | :--- | :--- |
| `ev_dec2c21c5b596f271d5d22a02e47a2089853c2438aaafb274e6edd07b12de364` | `ev_e5428ca0227ac9c5951c092890e6d6ae27e00181a7568240c36e846cefaabdf7` | `capture_browser_scenario` (`https://www.simplefiletools.com/`) | Homepage accessibility tree, DOM, and screenshot at settle; confirmed nav, 2-step workbench, radio modes, disabled `Compare documents`. |
| `ev_f5ad6a0e2d3cd4b5d0a3258e1196b05ee2538ea78b99a9af8abf9e0612b3b1e0` | `ev_511650f4d635a3612ec09d1e8d7e23bc554ed77ef9d7027a921fe6e107fe300c`, `ev_59329206c6659182148de24a97bfb772430001bc9ba15e942ebc57c52fd543bb` | `capture_browser_scenario` + `inspect_analysis_view` (`transactions`) | Confirmed sample PDF `200` fetches, `Ready` dropzones, `"Comparing…"` status, and in-flight `POST /api/v1/compare`. |
| `ev_02301dfb938d3a1d617944ceaef10fe361def8dc7402a69ce486128d191b5ed8` | `ev_7ea13e83bfa423141cd8b568fd29d63c813aedf3c7b50f2592e975145b6d85cd`, `ev_e47d0a9e8571b1d3cc58b82e13fb01a76ee11a6406e79dae9d47a94e456ef813`, `ev_ec5952b0d518658a595d8f546afabb0fa7db9170c09e95befa990b6547b3e434` | `capture_browser_scenario` (30s wait) + `inspect_analysis_view` (`request-failed`, `dom`) | Confirmed `net::ERR_CONNECTION_TIMED_OUT` on `POST /api/v1/compare`, UI error `alert`, and `FAQPage` / `WebApplication` JSON-LD. |
| `ev_fec434e525d972daee6a66e78813981154caee3522b60108bfd043f37ab68988` | `ev_76c97f3723e36b926bf36251828c9c42ce706d5475cfe9280f66c12135022092` | `capture_browser_scenario` (`Redline PDF` radio + `/api`) | Verified radio toggle and captured `/api` documentation (fields, JSON schema, limits, error codes). |
| `ev_4a28f9b275793dddd8c5be963aeea2f61a2f41b637137302c008c606992176fe` | `ev_2f7698c15ffab38d2fb1ec1404469cb9a2baa7dbc8eae16137e24594337f3014` | `capture_browser_scenario` (`https://www.simplefiletools.com/pricing`) | Captured `/pricing` tiers (`Free`, `Business`, `Enterprise`) and feature matrix. |

---

## 9. Limitations of the Investigation & Unverified Assumptions

### Observed Investigation Limitations
1. **Comparison API Timeout (Primary Blocker):** `POST https://api.simplefiletools.com/api/v1/compare` returned `net::ERR_CONNECTION_TIMED_OUT` (`ev_e47d0a9e8571b1d3cc58b82e13fb01a76ee11a6406e79dae9d47a94e456ef813`). Therefore:
   - PDF comparison did **not** complete during our session.
   - The post-comparison **results viewer was not directly inspected**.
   - Live change-list navigation, synced side-by-side scrolling/highlights, rendered redline PDF styling, and browser download controls remain **unobserved**.
2. **Unauthenticated Scope:** Did not sign in (`/login`) or purchase a plan; account dashboard, usage/quota UI, and 100-page handling were not observed.
3. **Custom Upload Edge Cases:** Did not upload local malformed, password-protected, or image-only PDFs to observe UI validation errors.

### Unverified Assumptions
- *Assumption:* The web UI's Side-by-Side view renders or embeds the `html` output documented on `/api`, and the Redline PDF mode triggers or offers a download of `redline_pdf`.
- *Assumption:* The `ERR_CONNECTION_TIMED_OUT` on `api.simplefiletools.com` reflects a transient outage or network/firewall reachability issue at the time of testing (`2026-12-02T16:10Z`), rather than permanent removal of the API.

---

## 10. Implications for BidLens

### Reasonable Interpretations & Product Takeaways
- **Strengths to Emulate:**
  1. **Zero-friction entry & one-click sample workflow** (e.g., *"Try with sample tender & addendum"*).
  2. **Content-aligned, layout-aware deterministic diffing** that strips repeating headers/footers/page numbers and separates `substantive`, `formatting`, and `whitespace` changes.
  3. **Dual output** combining an interactive side-by-side review view with a portable Redline PDF for audit trails.
- **Opportunities Where BidLens Should Differentiate:**
  1. **Multi-Document & Corrigendum Workflows:** Compare a base RFP/tender against sequential addenda/corrigenda or multiple vendor bids rather than only two stateless files.
  2. **Procurement-Specific Semantic Classification:** Categorize changes by domain impact (*BOQ / Pricing*, *Technical Specs*, *Delivery / Milestones*, *Eligibility / Compliance*, *Legal / Indemnity*) instead of generic 280-char snippets.
  3. **Structured Table & BOQ Diffing:** Diff line-item tables, quantities, and units explicitly.
  4. **OCR Resilience & Review Workspace:** Support scanned tender/addendum PDFs via OCR and provide reviewer status/comment/RFI-export workflows.
  5. **Resilient Processing:** Avoid a single-point-of-failure external API timeout blocking the entire user experience.
