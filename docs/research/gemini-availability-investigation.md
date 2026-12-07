# Gemini Availability & Retry Investigation

**Project:** BidLens  
**Date (UTC):** 2026-12-07  
**Production Backend:** `https://bidlens-api-4cpj.onrender.com`  
**Configured Production Model:** `gemini-3.5-flash-lite`

---

## 1. Production Health & Log Access Findings

- **Live Production Health Check (`GET https://bidlens-api-4cpj.onrender.com/api/health`):**
  - Returned **HTTP `200 OK`**:
    ```json
    {"status":"ok","app_name":"BidLens API","version":"1.0.0","configured_model":"gemini-3.5-flash-lite","gemini_configured":true,"max_upload_mb":15,"max_total_pages":120}
    ```
- **Render Dashboard Logs Limitation:**
  - `render` CLI is not installed on this machine, and Chrome remote debugging (`DevToolsActivePort`) was unavailable for browser-based inspection of `https://dashboard.render.com/`.
  - Consequently, exact historical Render server log lines, timestamps, and whether production requests failed exclusively with `503` vs. `429`/`504` could **not** be directly observed from this session.
- **Code-Path Analysis (`backend/app/services/gemini_client.py`):**
  - In `GeminiExtractionProvider.extract()`, `client.models.generate_content(...)` runs with `response_mime_type="application/json"` and `response_schema=LLMExtractionResult`.
  - When Gemini returns HTTP `503` (`genai_errors.ServerError`, subclass of `APIError`), the failure occurs **inside `generate_content` before structured-output JSON parsing (`model_validate_json`)**, and `gemini_client.py` raises `UpstreamAIError` (HTTP `502` with message `"AI model is temporarily overloaded (503 UNAVAILABLE)..."`).

---

## 2. Gemini 4 Hydrogen Verification (`gemini-4-hydrogen`)

- **Official Documentation (`https://ai.google.dev/gemini-api/docs/models/gemini-4-hydrogen`):**
  - Returned **HTTP `200 OK`**, confirming `gemini-4-hydrogen` is an official documented model identifier.
- **Live Minimal Structured-Output Smoke Test (`2026-12-07T15:13:27.846605+00:00`):**
  - **SDK:** `google-genai==3.7.0`
  - **Request:** Minimal `generate_content` with `MinimalSmoke(status: str, model_name: str)`, `temperature=0.0`, `response_mime_type="application/json"`.
  - **Result:** **`ServerError: 503 UNAVAILABLE`** after **`8.282s`**:
    `{'error': {'code': 503, 'message': 'This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.', 'status': 'UNAVAILABLE'}}`
  - **Structured-Output Validation:** Not reached because the API returned `503 UNAVAILABLE`.

---

## 3. Single-Page Extraction Test (Skipped)

- Per investigation protocol, the single-page IIT Hyderabad (`GEM/2026/B/8125646`) extraction test with `gemini-4-hydrogen` was **not executed** because the minimal `gemini-4-hydrogen` smoke test returned `503 UNAVAILABLE`.

---

## 4. SDK & Client Retry-Handling Findings

Inspected `google-genai==3.7.0` (`google/genai/_api_client.py`) and `backend/app/services/gemini_client.py`:
- `genai.Client(api_key=...)` initializes `client._api_client._http_options.retry_options` to **`None`** by default.
- In `_api_client.py`, `retry_args(None)` returns `{'stop': tenacity.stop_after_attempt(1), 'reraise': True}` (**zero retries** by default).
- When `HttpRetryOptions` *is* supplied, the SDK's `_RETRY_HTTP_STATUS_CODES` includes `(429, 503)` with `tenacity.wait_exponential_jitter` (default `_RETRY_ATTEMPTS = 5`, `initial = 1.0s`, `max = 60.0s`, `exp_base = 2`, `jitter = 1`), and does **not** parse `Retry-After` headers.

**Recommended Retry Design (for next implementation pass):**
1. Add bounded exponential backoff with jitter in `GeminiExtractionProvider` for transient `503` (and optionally `429`) responses: **maximum 3 total attempts** (1 initial + 2 retries), respecting `Retry-After` when present and bounded within `request_timeout_seconds`.
2. **Never** retry permanent errors (`400`, `401`, `403`, `404`, `ValidationError`).
3. **Never** silently switch models.

---

## 5. Production Model Recommendation

- **Do NOT switch the production Render model to `gemini-4-hydrogen` at this time.**
- `gemini-4-hydrogen` returned live `503 UNAVAILABLE` during testing, whereas `gemini-3.5-flash-lite` remains the only model verified to complete full structured extraction on `GEM/2026/B/8125646` (`4.485s`).
- Keep `gemini-3.5-flash-lite` on Render and add bounded `503` retry handling (max 3 attempts + `Retry-After`) in a follow-up change.
