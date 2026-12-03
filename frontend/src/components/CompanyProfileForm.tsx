import React, { useState } from "react";
import { CompanyProfile, SupplierRole, UdyamCategory } from "../types/bidlens";

interface Props {
  profile: CompanyProfile;
  onChange: (next: CompanyProfile) => void;
  onReset: () => void;
}

function splitCsv(val: string): string[] {
  return val
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
}

export const CompanyProfileForm: React.FC<Props> = ({ profile, onChange, onReset }) => {
  const [newFy, setNewFy] = useState("2025-26");
  const [newTurnover, setNewTurnover] = useState("");
  const [savedNotice, setSavedNotice] = useState(false);

  const update = (patch: Partial<CompanyProfile>) => {
    onChange({ ...profile, ...patch, is_self_declared: true });
    setSavedNotice(true);
    window.setTimeout(() => setSavedNotice(false), 1800);
  };

  const addFyRow = () => {
    const fy = newFy.trim();
    const amount = Number(newTurnover);
    if (!fy || Number.isNaN(amount) || amount < 0) return;
    update({
      annual_turnover_by_fy: {
        ...profile.annual_turnover_by_fy,
        [fy]: amount,
      },
    });
    setNewTurnover("");
  };

  const removeFy = (fy: string) => {
    const copy = { ...profile.annual_turnover_by_fy };
    delete copy[fy];
    update({ annual_turnover_by_fy: copy });
  };

  return (
    <div className="card">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "1rem", flexWrap: "wrap" }}>
        <div>
          <h2 style={{ marginBottom: "0.25rem" }}>Company Profile (Self-Declared)</h2>
          <p style={{ margin: 0, color: "var(--text-muted)", fontSize: "0.88rem" }}>
            Saved locally in your browser (<code>localStorage</code>). Never stored on the server.
          </p>
        </div>
        <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
          {savedNotice && <span className="badge badge-success">Saved locally</span>}
          <button type="button" className="btn btn-secondary" onClick={onReset}>
            Reset Profile
          </button>
        </div>
      </div>

      <div className="banner banner-info" style={{ marginTop: "1rem" }}>
        <strong>Self-Declaration Notice:</strong> All profile entries are self-declared. BidLens does not independently verify Udyam, GST, DPIIT Startup, or ISO certificates.
      </div>

      <div className="grid-2">
        <div className="field-group">
          <label htmlFor="company_name">Company Name</label>
          <input
            id="company_name"
            value={profile.company_name ?? ""}
            onChange={(e) => update({ company_name: e.target.value })}
            placeholder="e.g., Deccan Precision Systems Pvt. Ltd."
          />
        </div>

        <div className="field-group">
          <label htmlFor="supplier_role">Supplier Role</label>
          <select
            id="supplier_role"
            value={profile.supplier_role}
            onChange={(e) => update({ supplier_role: e.target.value as SupplierRole })}
          >
            <option value="manufacturer">Manufacturer (OEM)</option>
            <option value="trader">Trader</option>
            <option value="distributor">Distributor</option>
            <option value="authorized_reseller">Authorized Reseller</option>
            <option value="other">Other</option>
          </select>
        </div>

        <div className="field-group">
          <label htmlFor="business_type">Business Type</label>
          <input
            id="business_type"
            value={profile.business_type ?? ""}
            onChange={(e) => update({ business_type: e.target.value })}
            placeholder="e.g., Proprietorship, LLP, Private Limited"
          />
        </div>

        <div className="field-group">
          <label htmlFor="years_experience">Years of Relevant Experience</label>
          <input
            id="years_experience"
            type="number"
            min="0"
            step="0.5"
            value={profile.years_experience ?? ""}
            onChange={(e) =>
              update({ years_experience: e.target.value === "" ? null : Number(e.target.value) })
            }
            placeholder="e.g., 4"
          />
        </div>
      </div>

      <div className="field-group">
        <label htmlFor="product_categories">Relevant Product Categories (comma-separated)</label>
        <input
          id="product_categories"
          value={profile.product_categories.join(", ")}
          onChange={(e) => update({ product_categories: splitCsv(e.target.value) })}
          placeholder="e.g., Rack Servers, Lab Instruments, Medical Consumables"
        />
      </div>

      <div className="card" style={{ background: "var(--surface-alt)" }}>
        <h3 style={{ fontSize: "1rem", marginBottom: "0.5rem" }}>Annual Turnover by Financial Year ({profile.currency})</h3>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Financial Year</th>
                <th>Annual Turnover ({profile.currency})</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(profile.annual_turnover_by_fy).map(([fy, amount]) => (
                <tr key={fy}>
                  <td><strong>{fy}</strong></td>
                  <td>
                    <input
                      aria-label={`Turnover for ${fy}`}
                      type="number"
                      min="0"
                      value={amount}
                      onChange={(e) =>
                        update({
                          annual_turnover_by_fy: {
                            ...profile.annual_turnover_by_fy,
                            [fy]: Number(e.target.value) || 0,
                          },
                        })
                      }
                    />
                  </td>
                  <td>
                    <button type="button" className="btn btn-secondary" onClick={() => removeFy(fy)}>
                      Remove
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div style={{ display: "flex", gap: "0.5rem", marginTop: "0.75rem", flexWrap: "wrap" }}>
          <input
            aria-label="New Financial Year"
            value={newFy}
            onChange={(e) => setNewFy(e.target.value)}
            placeholder="FY (e.g., 2025-26)"
            style={{ padding: "0.45rem 0.6rem", border: "1px solid var(--border)", borderRadius: "6px" }}
          />
          <input
            aria-label="New FY Turnover Amount"
            type="number"
            min="0"
            value={newTurnover}
            onChange={(e) => setNewTurnover(e.target.value)}
            placeholder="Amount in INR (e.g., 7500000)"
            style={{ padding: "0.45rem 0.6rem", border: "1px solid var(--border)", borderRadius: "6px", minWidth: "220px" }}
          />
          <button type="button" className="btn btn-secondary" onClick={addFyRow}>
            Add Financial Year
          </button>
        </div>
      </div>

      <div className="grid-2">
        <div className="field-group">
          <label htmlFor="gst_registered">GST Registration Status</label>
          <select
            id="gst_registered"
            value={profile.gst_registered === null ? "unknown" : profile.gst_registered ? "yes" : "no"}
            onChange={(e) =>
              update({
                gst_registered: e.target.value === "unknown" ? null : e.target.value === "yes",
              })
            }
          >
            <option value="unknown">Not specified</option>
            <option value="yes">Registered (Active GSTIN)</option>
            <option value="no">Not Registered</option>
          </select>
        </div>

        <div className="field-group">
          <label htmlFor="udyam_registered">Udyam (MSE) Registration Status</label>
          <select
            id="udyam_registered"
            value={profile.udyam_registered === null ? "unknown" : profile.udyam_registered ? "yes" : "no"}
            onChange={(e) =>
              update({
                udyam_registered: e.target.value === "unknown" ? null : e.target.value === "yes",
              })
            }
          >
            <option value="unknown">Not specified</option>
            <option value="yes">Udyam Registered</option>
            <option value="no">Not Registered</option>
          </select>
        </div>

        <div className="field-group">
          <label htmlFor="udyam_category">Udyam Enterprise Category</label>
          <select
            id="udyam_category"
            value={profile.udyam_category}
            onChange={(e) => update({ udyam_category: e.target.value as UdyamCategory })}
          >
            <option value="not_applicable">Not Applicable / Unknown</option>
            <option value="micro">Micro</option>
            <option value="small">Small</option>
            <option value="medium">Medium</option>
          </select>
        </div>

        <div className="field-group">
          <label htmlFor="dpiit_startup">DPIIT Startup Recognition</label>
          <select
            id="dpiit_startup"
            value={profile.dpiit_startup === null ? "unknown" : profile.dpiit_startup ? "yes" : "no"}
            onChange={(e) =>
              update({
                dpiit_startup: e.target.value === "unknown" ? null : e.target.value === "yes",
              })
            }
          >
            <option value="unknown">Not specified</option>
            <option value="yes">Recognized</option>
            <option value="no">Not Recognized</option>
          </select>
        </div>
      </div>

      <div className="grid-2">
        <div className="field-group">
          <label htmlFor="certifications">Certifications (comma-separated)</label>
          <input
            id="certifications"
            value={profile.certifications.join(", ")}
            onChange={(e) => update({ certifications: splitCsv(e.target.value) })}
            placeholder="e.g., ISO 9001:2015, BIS, CE"
          />
        </div>

        <div className="field-group">
          <label htmlFor="other_registrations">Other Registrations (comma-separated)</label>
          <input
            id="other_registrations"
            value={profile.other_registrations.join(", ")}
            onChange={(e) => update({ other_registrations: splitCsv(e.target.value) })}
            placeholder="e.g., GeM Seller ID, NSIC"
          />
        </div>
      </div>

      <div className="field-group">
        <label htmlFor="available_documents">Available Submission Documents (comma-separated)</label>
        <input
          id="available_documents"
          value={profile.available_documents.join(", ")}
          onChange={(e) => update({ available_documents: splitCsv(e.target.value) })}
          placeholder="e.g., PAN, GST Certificate, CA Turnover Certificate, Past POs"
        />
      </div>

      <div className="field-group">
        <label htmlFor="self_declared_notes">Self-Declaration Notes (Optional)</label>
        <textarea
          id="self_declared_notes"
          rows={2}
          value={profile.self_declared_notes ?? ""}
          onChange={(e) => update({ self_declared_notes: e.target.value })}
          placeholder="Identify which items are self-declared and what certificates still need renewal or verification."
        />
      </div>
    </div>
  );
};
