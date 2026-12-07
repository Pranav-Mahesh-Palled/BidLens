# BidLens — Tender Revision Impact & Readiness Workbench

**BidLens** is a stateless, evidence-grounded procurement workbench built for MSMEs and small suppliers preparing bids for Indian government goods procurement tenders.

> **Disclaimer:** BidLens is an informational review aid—not a legal or procurement eligibility authority. Always verify all requirements, exemptions, and corrigenda directly against the official tender documents.

---

## BidLens Live Demo

- **Live Application:** https://bid-lens-cy25w44sn-nxt-wave-academy.vercel.app/
- **Demonstration Video (GitHub):** [BidLens-Demonstration.mp4](https://github.com/Pranav-Mahesh-Palled/BidLens/blob/main/docs/demo/BidLens-Demonstration.mp4)
- **Google Drive Demonstration:** https://drive.google.com/file/d/1p_HLGHi55R3juKLTHASIJbg_jSRk6zFp/view?usp=sharing

End-to-end walkthrough of BidLens on the live deployment: uploading an Indian government tender PDF and corrigendum, configuring a supplier profile, running evidence-verified Gemini extraction, inspecting the requirements, corrigendum change ledger, readiness assessment, and evidence audit, and exporting the downloadable Markdown readiness report.

---

## Key Capabilities

- **Searchable PDF Ingestion (`pypdf`):** Accepts an original tender PDF and an optional corrigendum/amendment PDF (delta-style or revised), validating PDF signatures, size/page caps, and selectable text layers (no OCR in MVP).
- **Privacy & Data Handling:** BidLens is stateless—uploaded PDFs are processed in temporary backend storage and deleted immediately after the request, and `CompanyProfile` data stays in browser `localStorage` only. However, extracted tender text is transmitted over HTTPS to Google's Gemini API for structured extraction (governed by Google's API terms). Upload public tender documents only; do not upload confidential business records.
- **Structured AI Extraction (`google-genai` + Pydantic):** Extracts categorized requirements and corrigendum changes with `gemini-3.5-flash-lite` (configurable via `GEMINI_MODEL`).
- **4-Part Backend Evidence Verification:** Verifies that every cited page exists, the supporting quotation appears on that page (with safe whitespace normalization), and numeric values/units match the quotation. Missing or unverifiable evidence forces `manual_review_required = true`.
- **9-Classification Corrigendum Change Ledger:** `ADDED`, `MODIFIED`, `REMOVED`, `CLARIFICATION`, `DEADLINE_CHANGED`, `SECURITY_CHANGED`, `TECHNICAL_CHANGED`, `EXPERIENCE_CHANGED`, and `AMBIGUOUS`.
- **Deterministic Readiness Assessment:** Compares numeric/boolean criteria against a self-declared Company Profile (`localStorage` only) using four non-legal statuses: `MEETS_DECLARED_PROFILE`, `POTENTIAL_GAP`, `INFORMATION_MISSING`, and `MANUAL_REVIEW_REQUIRED` (never auto-deciding MSE/Startup exemptions, technical specs, or MAF authenticity).
- **Report Export:** Download Markdown (`.md`), JSON (`.json`), or print/save as PDF.

---

## Repository Structure

```text
BidLens/
├── backend/              # FastAPI + pypdf + Google GenAI SDK + pytest
├── frontend/             # React + TypeScript + Vite + Vitest
├── docs/                 # Locked spec, architecture, research, and WORKLOG
├── render.yaml           # Render Web Service deployment blueprint
├── .env.example          # Sample environment variables (no secrets)
└── README.md
```

---

## Local Development

### 1. Backend (FastAPI)

```powershell
cd backend
copy .env.example .env
# Edit backend\.env and set GEMINI_API_KEY=<your-key>
uv venv .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Health check: `http://localhost:8000/api/health`

### 2. Frontend (React + Vite)

```powershell
cd frontend
copy .env.example .env
npm install
npm run dev
```

Open: `http://localhost:5173`

---

## Running Tests

### Backend (`pytest`)
```powershell
cd backend
.venv\Scripts\python.exe -m pytest -v
```

### Frontend (`vitest` & production build)
```powershell
cd frontend
npm test
npm run build
```

---

## Deployment

### Backend on Render (Blueprint — Free Instance)
1. In Render, create a **New Blueprint Instance** connected to this GitHub repository, keeping the Blueprint **root directory at the repository root** so Render discovers `render.yaml` (`plan: free`, `rootDir: backend`, and `healthCheckPath: /api/health` are already configured inside `render.yaml`).
2. When prompted for `sync: false` environment variables, set `GEMINI_API_KEY` (secret) and `FRONTEND_ORIGIN` (your deployed Vercel URL, e.g., `https://bidlens.vercel.app`, with no trailing slash).
3. Verify `GEMINI_MODEL=gemini-3.5-flash-lite`, `APP_ENV=production`, and `TRUST_PROXY_HEADERS=true` are active, and confirm `GET https://<your-render-service>.onrender.com/api/health` returns HTTP `200`.

> **Free Instance Behaviour:** The backend uses Render's **Free** compute plan, which is intended for testing and hobby projects rather than production workloads. Free instances spin down after 15 minutes of inactivity, so the first request after spin-down may take approximately one minute while the container wakes up.

### Frontend on Vercel
1. Import this GitHub repository into Vercel with:
   - **Root Directory:** `frontend`
   - **Framework Preset:** `Vite`
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
2. Set `VITE_API_BASE_URL` to your deployed Render service's base URL **without `/api`** (for example, `https://bidlens-api.onrender.com`).
3. Deploy (SPA fallback is configured in `frontend/vercel.json`) and update Render's `FRONTEND_ORIGIN` to match the final Vercel URL.
