import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import { PROFILE_STORAGE_KEY } from "./services/profileStorage";
import { SYNTHETIC_DEMO_ANALYSIS } from "./utils/demoData";

describe("BidLens Workbench", () => {
  beforeEach(() => {
    window.localStorage.clear();
    vi.restoreAllMocks();
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.endsWith("/api/health")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              status: "ok",
              app_name: "BidLens API",
              version: "1.0.0",
              configured_model: "gemini-3.8-flash",
              gemini_configured: false,
              max_upload_mb: 15,
              max_total_pages: 120,
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      return Promise.resolve(new Response(JSON.stringify({ detail: "Not mocked" }), { status: 500 }));
    });
  });

  it("validates upload form when no PDF is selected", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: /2\. Tender Upload/i }));
    fireEvent.click(screen.getByRole("button", { name: /Analyze Tender & Readiness/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/Please select an original tender PDF/i);
  });

  it("persists company profile fields in localStorage", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: /3\. Company Profile/i }));
    const nameInput = screen.getByLabelText(/Company Name/i);
    fireEvent.change(nameInput, { target: { value: "Apex Engineering Works" } });

    const stored = JSON.parse(window.localStorage.getItem(PROFILE_STORAGE_KEY) || "{}");
    expect(stored.company_name).toBe("Apex Engineering Works");
  });

  it("displays backend API error message when analysis fails", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.endsWith("/api/health")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              status: "ok",
              app_name: "BidLens API",
              version: "1.0.0",
              configured_model: "gemini-3.8-flash",
              gemini_configured: true,
              max_upload_mb: 15,
              max_total_pages: 120,
            }),
            { status: 200 }
          )
        );
      }
      return Promise.resolve(
        new Response(JSON.stringify({ detail: "Scanned PDF detected; OCR is out of scope." }), {
          status: 422,
          headers: { "Content-Type": "application/json" },
        })
      );
    });

    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: /2\. Tender Upload/i }));

    const fileInput = screen.getByLabelText(/Original Tender PDF/i);
    const pdfFile = new File(["%PDF-1.4 dummy"], "scanned.pdf", { type: "application/pdf" });
    fireEvent.change(fileInput, { target: { files: [pdfFile] } });

    fireEvent.click(screen.getByRole("button", { name: /Analyze Tender & Readiness/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(/Scanned PDF detected/i);
  });

  it("renders synthetic demo change ledger, readiness statuses, and downloads report", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.endsWith("/api/health")) {
        return Promise.resolve(new Response(JSON.stringify({ status: "ok", configured_model: "gemini-3.8-flash", gemini_configured: false, max_upload_mb: 15, max_total_pages: 120 }), { status: 200 }));
      }
      return Promise.resolve(new Response(JSON.stringify(SYNTHETIC_DEMO_ANALYSIS), { status: 200 }));
    });

    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: /Load Synthetic Demo Preview/i }));

    expect(await screen.findByText(/Readiness Assessment \(Advisory Only\)/i)).toBeInTheDocument();
    expect(screen.getAllByText(/MEETS_DECLARED_PROFILE/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/MANUAL_REVIEW_REQUIRED/i).length).toBeGreaterThan(0);

    fireEvent.click(screen.getByRole("button", { name: /6\. Change Ledger/i }));
    expect((await screen.findAllByText(/TECHNICAL_CHANGED/i)).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/DEADLINE_CHANGED/i).length).toBeGreaterThan(0);

    fireEvent.click(screen.getByRole("button", { name: /9\. Report Export/i }));
    const mdBtn = await screen.findByRole("button", { name: /Download Markdown/i });
    fireEvent.click(mdBtn);
    await waitFor(() => {
      expect(URL.createObjectURL).toHaveBeenCalled();
    });
  });
});
