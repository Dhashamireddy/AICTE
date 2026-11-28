import { useState } from "react";
import { AlertCircle, Loader2, RefreshCw } from "lucide-react";
import { CHECKLIST_STATUSES } from "../../constants/options.js";
import { generateChecklist, updateChecklistItem } from "../../services/api.js";
import { formatSource } from "../../utils/format.js";
import ProgressBar from "../ProgressBar.jsx";
import VerificationBadge from "../VerificationBadge.jsx";

function ChecklistRow({ item, busy, onStatusChange }) {
  const requirement = item.requirement;
  return (
    <li className={`check-row check-${item.status}`}>
      <div className="check-main">
        <div className="check-title">
          <strong>{requirement.title}</strong>
          <VerificationBadge verified={requirement.verified} />
        </div>
        <p>{requirement.explanation}</p>
        <p className="req-source">Source: {formatSource(requirement) ?? "No handbook reference yet"}</p>
      </div>
      <label className="check-status">
        <span className="visually-hidden">Status for {requirement.title}</span>
        <select value={item.status} disabled={busy} onChange={(e) => onStatusChange(item, e.target.value)}>
          {CHECKLIST_STATUSES.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
        </select>
      </label>
    </li>
  );
}

// Display only: the two checklists plus overall progress.
export function ChecklistView({ checklist, busy, onStatusChange }) {
  const sections = [
    ["infrastructure", "Infrastructure checklist"],
    ["document", "Document checklist"],
  ];
  return (
    <>
      <div className="card progress-card">
        <p className="big-number">{checklist.summary.percent_complete}%</p>
        <ProgressBar percent={checklist.summary.percent_complete} label="Overall checklist progress" />
        <p className="section-help">
          {checklist.summary.done} of {checklist.summary.total} items done.
        </p>
      </div>
      {sections.map(([type, title]) => {
        const items = checklist.items.filter((i) => i.item_type === type);
        return (
          <section key={type} className="req-group" aria-labelledby={`check-${type}`}>
            <h3 id={`check-${type}`} className="group-title">{title}</h3>
            {items.length === 0 ? (
              <p className="empty-state">No items in this checklist.</p>
            ) : (
              <ul className="check-list">
                {items.map((item) => <ChecklistRow key={item.id} item={item} busy={busy} onStatusChange={onStatusChange} />)}
              </ul>
            )}
          </section>
        );
      })}
    </>
  );
}

export default function ChecklistPanel({ applicationId, hasHandbook, checklist }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function run(action) {
    setBusy(true);
    setError("");
    try {
      await action();
      checklist.reload();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (!hasHandbook) return <p className="empty-state">Choose a handbook edition to build your checklists.</p>;

  const data = checklist.data;
  const hasItems = data && data.summary.total > 0;

  return (
    <>
      {error && <div className="alert alert-error" role="alert"><AlertCircle size={20} aria-hidden="true" /><span>{error}</span></div>}
      {checklist.status === "error" && !data && (
        <div className="alert alert-error" role="alert"><AlertCircle size={20} aria-hidden="true" /><span>{checklist.error.message}</span></div>
      )}
      <div className="btn-row panel-actions">
        <button type="button" className="btn btn-primary" disabled={busy}
          onClick={() => run(() => generateChecklist(applicationId))}>
          {busy ? <Loader2 size={18} className="spin" aria-hidden="true" /> : <RefreshCw size={18} aria-hidden="true" />}
          {hasItems ? "Update checklist from requirements" : "Generate checklist"}
        </button>
      </div>
      {hasItems ? (
        <ChecklistView
          checklist={data}
          busy={busy}
          onStatusChange={(item, status) => run(() => updateChecklistItem(item.id, { status }))}
        />
      ) : (
        <p className="empty-state">
          {checklist.status === "loading" ? "Loading checklist..." : "No checklist yet. Generate it from your applicable requirements."}
        </p>
      )}
    </>
  );
}