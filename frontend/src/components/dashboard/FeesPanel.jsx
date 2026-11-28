import { useState } from "react";
import { AlertCircle, AlertTriangle, Calculator, Loader2 } from "lucide-react";
import { FEE_BASIS, labelFor } from "../../constants/options.js";
import { useAsync } from "../../hooks/useAsync.js";
import { calculateFeeEstimate, getLatestFeeEstimate } from "../../services/api.js";
import { formatDateTime, formatInr, formatSource } from "../../utils/format.js";
import VerificationBadge from "../VerificationBadge.jsx";

// Display only: the breakdown table, total and assumptions.
export function FeeEstimateView({ estimate }) {
  return (
    <>
      {estimate.has_unverified_fees && (
        <div className="alert alert-warn" role="status">
          <AlertTriangle size={20} aria-hidden="true" />
          <span>This estimate includes unverified amounts. Check them against the official handbook before relying on them.</span>
        </div>
      )}
      <div className="table-wrap">
        <table className="fee-table">
          <caption className="visually-hidden">Fee breakdown</caption>
          <thead>
            <tr><th scope="col">Fee</th><th scope="col">Basis</th><th scope="col">Unit amount</th><th scope="col">Quantity</th><th scope="col">Total</th><th scope="col">Status</th></tr>
          </thead>
          <tbody>
            {estimate.breakdown.length === 0 && (
              <tr><td colSpan="6">No fee rules applied.</td></tr>
            )}
            {estimate.breakdown.map((line) => (
              <tr key={line.rule_id}>
                <th scope="row">{line.name}</th>
                <td>{labelFor(FEE_BASIS, line.calculation_type)}</td>
                <td>{formatInr(line.unit_amount_inr)}</td>
                <td>{line.quantity}</td>
                <td>{formatInr(line.line_total_inr)}</td>
                <td>
                  <VerificationBadge verified={line.verified} />
                  <span className="req-source">{formatSource(line) ?? "No handbook reference yet"}</span>
                </td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr><th scope="row" colSpan="4">Estimated total</th><td colSpan="2"><strong>{formatInr(estimate.total_inr)}</strong></td></tr>
          </tfoot>
        </table>
      </div>
      <section className="card" aria-labelledby="assumptions-heading">
        <h3 id="assumptions-heading" className="card-title">Assumptions</h3>
        <ul className="assumption-list">
          {estimate.assumptions.map((a) => <li key={a}>{a}</li>)}
        </ul>
        <p className="section-help">Calculated on {formatDateTime(estimate.created_at)}.</p>
      </section>
    </>
  );
}

export default function FeesPanel({ applicationId, hasHandbook }) {
  const latest = useAsync(
    () => (hasHandbook ? getLatestFeeEstimate(applicationId) : Promise.resolve(null)),
    [applicationId, hasHandbook]
  );
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function handleCalculate() {
    setBusy(true);
    setError("");
    try {
      await calculateFeeEstimate(applicationId);
      latest.reload();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (!hasHandbook) return <p className="empty-state">Choose a handbook edition to estimate fees.</p>;

  return (
    <>
      {error && <div className="alert alert-error" role="alert"><AlertCircle size={20} aria-hidden="true" /><span>{error}</span></div>}
      <div className="btn-row panel-actions">
        <button type="button" className="btn btn-primary" onClick={handleCalculate} disabled={busy}>
          {busy ? <Loader2 size={18} className="spin" aria-hidden="true" /> : <Calculator size={18} aria-hidden="true" />}
          {latest.data ? "Recalculate fees" : "Calculate fee estimate"}
        </button>
      </div>
      {latest.data ? (
        <FeeEstimateView estimate={latest.data} />
      ) : (
        <p className="empty-state">{latest.status === "loading" ? "Loading..." : "No fee estimate yet. Calculate one from the fee rules stored for your handbook edition."}</p>
      )}
    </>
  );
}