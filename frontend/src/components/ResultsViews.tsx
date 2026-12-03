import React, { useState } from "react";
import {
  AnalysisResponse,
  ChangeClassification,
  ReadinessStatus,
} from "../types/bidlens";

function statusBadgeClass(status: ReadinessStatus): string {
  switch (status) {
    case "MEETS_DECLARED_PROFILE":
      return "badge badge-success";
    case "POTENTIAL_GAP":
      return "badge badge-danger";
    case "INFORMATION_MISSING":
      return "badge badge-neutral";
    case "MANUAL_REVIEW_REQUIRED":
    default:
      return "badge badge-warning";
  }
}

function changeBadgeClass(ct: ChangeClassification): string {
  switch (ct) {
    case "CLARIFICATION":
      return "badge badge-neutral";
    case "AMBIGUOUS":
      return "badge badge-danger";
    case "DEADLINE_CHANGED":
    case "SECURITY_CHANGED":
    case "TECHNICAL_CHANGED":
    case "EXPERIENCE_CHANGED":
      return "badge badge-warning";
    default:
      return "badge badge-primary";
  }
}

export const RequirementsView: React.FC<{ analysis: AnalysisResponse }> = ({ analysis }) => {
  const [catFilter, setCatFilter] = useState<string>("all");
  const categories = ["all", ...Array.from(new Set(analysis.requirements.map((r) => r.category)))];
  const filtered =
    catFilter === "all"
      ? analysis.requirements
      : analysis.requirements.filter((r) => r.category === catFilter);

  return (
    <div className="card">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "1rem", flexWrap: "wrap" }}>
        <h2>Extracted Tender Requirements ({filtered.length})</h2>
        <select
          aria-label="Filter requirements by category"
          value={catFilter}
          onChange={(e) => setCatFilter(e.target.value)}
          style={{ padding: "0.45rem 0.65rem", borderRadius: "6px", border: "1px solid var(--border)" }}
        >
          {categories.map((c) => (
            <option key={c} value={c}>
              {c === "all" ? "All Categories" : c}
            </option>
          ))}
        </select>
      </div>

      {filtered.length === 0 ? (
        <p style={{ color: "var(--text-muted)" }}>No requirements extracted in this category.</p>
      ) : (
        filtered.map((req) => (
          <div key={req.requirement_id} className="card" style={{ background: "var(--surface-alt)" }}>
            <div style={{ display: "flex", justifyContent: "space-between", gap: "0.75rem", flexWrap: "wrap" }}>
              <div>
                <span className="badge badge-primary">{req.category}</span>{" "}
                <span className="badge badge-neutral">{req.mandatory_status}</span>{" "}
                {req.evidence.quote_verified ? (
                  <span className="badge badge-success">Quote Verified</span>
                ) : (
                  <span className="badge badge-danger">Unverified Quote</span>
                )}{" "}
                {req.manual_review_required && (
                  <span className="badge badge-warning">Manual Review Required</span>
                )}
              </div>
              <span style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>
                Confidence: {Math.round(req.confidence * 100)}%
              </span>
            </div>
            <h3 style={{ fontSize: "1rem", margin: "0.6rem 0 0.3rem" }}>{req.description}</h3>
            {req.threshold_or_condition && (
              <p style={{ margin: "0.2rem 0", fontSize: "0.88rem" }}>
                <strong>Threshold / Condition:</strong> {req.threshold_or_condition}
                {req.relevant_period ? ` (${req.relevant_period})` : ""}
              </p>
            )}
            <div className="quote-box">
              <strong>
                {req.evidence.filename} — Page {req.evidence.page_number}:
              </strong>{" "}
              “{req.evidence.quote}”
            </div>
            {req.review_reason && (
              <p style={{ margin: "0.3rem 0 0", fontSize: "0.84rem", color: "var(--warning)" }}>
                <strong>Review note:</strong> {req.review_reason}
              </p>
            )}
          </div>
        ))
      )}
    </div>
  );
};

export const ChangeLedgerView: React.FC<{ analysis: AnalysisResponse }> = ({ analysis }) => {
  const [typeFilter, setTypeFilter] = useState<string>("all");
  const types = ["all", ...Array.from(new Set(analysis.amendment_changes.map((c) => c.change_type)))];
  const filtered =
    typeFilter === "all"
      ? analysis.amendment_changes
      : analysis.amendment_changes.filter((c) => c.change_type === typeFilter);

  return (
    <div className="card">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "1rem", flexWrap: "wrap" }}>
        <h2>Corrigendum Change Ledger ({filtered.length})</h2>
        <select
          aria-label="Filter changes by classification"
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          style={{ padding: "0.45rem 0.65rem", borderRadius: "6px", border: "1px solid var(--border)" }}
        >
          {types.map((t) => (
            <option key={t} value={t}>
              {t === "all" ? "All Classifications" : t}
            </option>
          ))}
        </select>
      </div>

      {analysis.amendment_changes.length === 0 ? (
        <div className="banner banner-info">
          No corrigendum changes were reported (either no corrigendum PDF was uploaded or no explicit changes were found).
        </div>
      ) : (
        filtered.map((ch) => (
          <div key={ch.change_id} className="card" style={{ background: "var(--surface-alt)" }}>
            <div style={{ display: "flex", justifyContent: "space-between", gap: "0.75rem", flexWrap: "wrap" }}>
              <div>
                <span className={changeBadgeClass(ch.change_type)}>{ch.change_type}</span>{" "}
                {ch.manual_review_required && (
                  <span className="badge badge-warning">Manual Review</span>
                )}
              </div>
              <span style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>
                Confidence: {Math.round(ch.confidence * 100)}%
              </span>
            </div>
            <h3 style={{ fontSize: "1rem", margin: "0.6rem 0 0.35rem" }}>{ch.summary}</h3>
            <p style={{ margin: "0.2rem 0", fontSize: "0.88rem" }}>
              <strong>Difference:</strong> {ch.explanation}
            </p>
            <p style={{ margin: "0.2rem 0 0.6rem", fontSize: "0.88rem" }}>
              <strong>Potential Supplier Impact:</strong> {ch.potential_impact}
            </p>
            <div className="grid-2">
              <div className="quote-box">
                <strong>
                  Original {ch.original_evidence ? `(${ch.original_evidence.filename}, p. ${ch.original_evidence.page_number})` : "Clause"}:
                </strong>
                <div>{ch.original_quote ? `“${ch.original_quote}”` : "Not cited in original PDF."}</div>
              </div>
              <div className="quote-box" style={{ borderLeftColor: "var(--warning)" }}>
                <strong>
                  Amended ({ch.amendment_evidence.filename}, p. {ch.amendment_evidence.page_number}):
                </strong>
                <div>{ch.amended_quote ? `“${ch.amended_quote}”` : "—"}</div>
              </div>
            </div>
          </div>
        ))
      )}
    </div>
  );
};

export const ReadinessView: React.FC<{ analysis: AnalysisResponse }> = ({ analysis }) => {
  const counts = {
    meets: analysis.profile_comparisons.filter((c) => c.status === "MEETS_DECLARED_PROFILE").length,
    gap: analysis.profile_comparisons.filter((c) => c.status === "POTENTIAL_GAP").length,
    missing: analysis.profile_comparisons.filter((c) => c.status === "INFORMATION_MISSING").length,
    manual: analysis.profile_comparisons.filter((c) => c.status === "MANUAL_REVIEW_REQUIRED").length,
  };

  return (
    <div>
      <div className="card">
        <h2>Readiness Assessment (Advisory Only)</h2>
        <div className="banner banner-warning">
          BidLens compares extracted requirements against self-declared company facts. It is <strong>not</strong> a legal eligibility verdict and never auto-decides MSE/Startup exemptions, technical equivalence, or MAF authenticity.
        </div>
        <div className="grid-4" style={{ marginBottom: "1rem" }}>
          <div className="stat-box">
            <div className="stat-label">Meets Declared Profile</div>
            <div className="stat-value" style={{ color: "var(--success)" }}>{counts.meets}</div>
          </div>
          <div className="stat-box">
            <div className="stat-label">Potential Gap</div>
            <div className="stat-value" style={{ color: "var(--danger)" }}>{counts.gap}</div>
          </div>
          <div className="stat-box">
            <div className="stat-label">Information Missing</div>
            <div className="stat-value" style={{ color: "var(--neutral)" }}>{counts.missing}</div>
          </div>
          <div className="stat-box">
            <div className="stat-label">Manual Review Required</div>
            <div className="stat-value" style={{ color: "var(--warning)" }}>{counts.manual}</div>
          </div>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Requirement</th>
                <th>Status</th>
                <th>Explanation & Conditions to Verify</th>
              </tr>
            </thead>
            <tbody>
              {analysis.profile_comparisons.map((comp) => (
                <tr key={comp.requirement_id}>
                  <td>
                    <strong>{comp.requirement_description}</strong>
                    <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>{comp.category}</div>
                  </td>
                  <td>
                    <span className={statusBadgeClass(comp.status)}>{comp.status}</span>
                  </td>
                  <td>
                    <div>{comp.explanation}</div>
                    {comp.conditions_to_verify.length > 0 && (
                      <ul style={{ margin: "0.35rem 0 0 1.1rem", padding: 0, fontSize: "0.82rem", color: "var(--text-muted)" }}>
                        {comp.conditions_to_verify.map((cond, idx) => (
                          <li key={idx}>{cond}</li>
                        ))}
                      </ul>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card">
        <h3>Action Checklist</h3>
        {analysis.action_checklist.length === 0 ? (
          <p style={{ color: "var(--text-muted)" }}>No priority action items generated.</p>
        ) : (
          <ul>
            {analysis.action_checklist.map((item) => (
              <li key={item.action_id} style={{ marginBottom: "0.5rem" }}>
                <span className={item.priority === "HIGH" ? "badge badge-danger" : "badge badge-warning"}>
                  {item.priority}
                </span>{" "}
                <strong>{item.title}</strong> — {item.detail}
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
};

export const EvidenceView: React.FC<{ analysis: AnalysisResponse }> = ({ analysis }) => (
  <div className="card">
    <h2>Evidence & Source References</h2>
    <p style={{ color: "var(--text-muted)", fontSize: "0.88rem" }}>
      Every extracted requirement and amendment is checked against extracted PDF page text. Verified {analysis.evidence_summary.verified_requirements} of {analysis.evidence_summary.total_requirements} requirements and {analysis.evidence_summary.verified_changes} of {analysis.evidence_summary.total_changes} changes.
    </p>
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Source File</th>
            <th>Page</th>
            <th>Verification</th>
            <th>Exact Quotation</th>
          </tr>
        </thead>
        <tbody>
          {analysis.requirements.map((r) => (
            <tr key={r.requirement_id}>
              <td>{r.requirement_id}</td>
              <td>{r.evidence.filename}</td>
              <td>p. {r.evidence.page_number}</td>
              <td>
                <span className={r.evidence.quote_verified ? "badge badge-success" : "badge badge-danger"}>
                  {r.evidence.quote_verified ? "Verified" : "Unverified"}
                </span>
              </td>
              <td>“{r.evidence.quote}”</td>
            </tr>
          ))}
          {analysis.amendment_changes.map((c) => (
            <tr key={c.change_id}>
              <td>{c.change_id}</td>
              <td>{c.amendment_evidence.filename}</td>
              <td>p. {c.amendment_evidence.page_number}</td>
              <td>
                <span className={c.amendment_evidence.quote_verified ? "badge badge-success" : "badge badge-danger"}>
                  {c.amendment_evidence.quote_verified ? "Verified" : "Unverified"}
                </span>
              </td>
              <td>“{c.amendment_evidence.quote}”</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  </div>
);

export function buildMarkdownReport(analysis: AnalysisResponse): string {
  const lines: string[] = [
    `# BidLens Readiness Report`,
    ``,
    `- **Analysis ID:** ${analysis.analysis_id}`,
    `- **Tender Reference:** ${analysis.tender_metadata.tender_reference ?? "N/A"}`,
    `- **Title:** ${analysis.tender_metadata.tender_title ?? "N/A"}`,
    `- **Procuring Entity:** ${analysis.tender_metadata.procuring_entity ?? "N/A"}`,
    `- **Submission Deadline:** ${analysis.tender_metadata.submission_deadline ?? "N/A"}`,
    `- **Model Used:** ${analysis.model_used}`,
    ``,
    `> **Disclaimer:** ${analysis.disclaimer}`,
    ``,
    `## 1. Corrigendum Changes (${analysis.amendment_changes.length})`,
  ];
  for (const ch of analysis.amendment_changes) {
    lines.push(`- **[${ch.change_type}] ${ch.summary}** (${ch.amendment_evidence.filename}, p. ${ch.amendment_evidence.page_number}): ${ch.explanation}`);
  }
  lines.push("", `## 2. Readiness Assessment (${analysis.profile_comparisons.length})`);
  for (const comp of analysis.profile_comparisons) {
    lines.push(`- **[${comp.status}] ${comp.requirement_description}**: ${comp.explanation}`);
  }
  lines.push("", `## 3. Action Checklist (${analysis.action_checklist.length})`);
  for (const act of analysis.action_checklist) {
    lines.push(`- **[${act.priority}] ${act.title}**: ${act.detail}`);
  }
  return lines.join("\n");
}

export const ReportView: React.FC<{ analysis: AnalysisResponse }> = ({ analysis }) => {
  const triggerDownload = (filename: string, content: string, mime: string) => {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="card">
      <div className="no-print" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "1rem", flexWrap: "wrap", marginBottom: "1rem" }}>
        <h2 style={{ margin: 0 }}>Downloadable Readiness Report</h2>
        <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() =>
              triggerDownload(
                `bidlens-report-${analysis.analysis_id}.md`,
                buildMarkdownReport(analysis),
                "text/markdown;charset=utf-8"
              )
            }
          >
            Download Markdown (.md)
          </button>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() =>
              triggerDownload(
                `bidlens-report-${analysis.analysis_id}.json`,
                JSON.stringify(analysis, null, 2),
                "application/json;charset=utf-8"
              )
            }
          >
            Download JSON (.json)
          </button>
          <button type="button" className="btn btn-secondary" onClick={() => window.print()}>
            Print / Save PDF
          </button>
        </div>
      </div>

      <h3>{analysis.tender_metadata.tender_title ?? "Tender Analysis Summary"}</h3>
      <p style={{ fontSize: "0.9rem", color: "var(--text-muted)" }}>
        Reference: <strong>{analysis.tender_metadata.tender_reference ?? "N/A"}</strong> · Buyer:{" "}
        <strong>{analysis.tender_metadata.procuring_entity ?? "N/A"}</strong> · Deadline:{" "}
        <strong>{analysis.tender_metadata.submission_deadline ?? "N/A"}</strong>
      </p>

      <h4>Summary Metrics</h4>
      <ul>
        <li>Extracted Requirements: {analysis.evidence_summary.total_requirements} ({analysis.evidence_summary.verified_requirements} quote-verified)</li>
        <li>Corrigendum Changes: {analysis.evidence_summary.total_changes} ({analysis.evidence_summary.verified_changes} quote-verified)</li>
        <li>Action Items: {analysis.action_checklist.length}</li>
      </ul>

      <div className="banner banner-info">{analysis.disclaimer}</div>
    </div>
  );
};
