import { useState } from "react";
import { AlertCircle, Loader2 } from "lucide-react";
import { useAsync } from "../../hooks/useAsync.js";
import { getHandbooks, setApplicationHandbook } from "../../services/api.js";

// Shown when an application has no handbook edition yet.
export default function HandbookPicker({ applicationId, onSelected }) {
  const handbooks = useAsync(() => getHandbooks(), []);
  const [choice, setChoice] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  async function handleSave() {
    setSaving(true);
    setError("");
    try {
      await setApplicationHandbook(applicationId, Number(choice));
      onSelected();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  const items = handbooks.data ?? [];

  return (
    <section className="card picker-card" aria-labelledby="picker-heading">
      <h2 id="picker-heading" className="card-title">Choose a handbook edition</h2>
      <p>
        Requirements, checklists and fees are matched to one handbook edition. Choose it to see
        your guidance. <strong>This cannot be changed later</strong>, so that editions are never mixed.
      </p>
      {error && <div className="alert alert-error" role="alert"><AlertCircle size={20} aria-hidden="true" /><span>{error}</span></div>}
      {handbooks.status === "ok" && items.length === 0 ? (
        <p className="section-help">No handbook editions have been added yet.</p>
      ) : (
        <div className="btn-row">
          <label htmlFor="picker-select" className="visually-hidden">Handbook edition</label>
          <select id="picker-select" value={choice} onChange={(e) => setChoice(e.target.value)} disabled={handbooks.status !== "ok"}>
            <option value="">Select an edition</option>
            {items.map((h) => (
              <option key={h.id} value={h.id}>
                {h.edition_name}{h.academic_year ? ` (${h.academic_year})` : ""}{h.is_official ? "" : " - unofficial source"}
              </option>
            ))}
          </select>
          <button type="button" className="btn btn-primary" onClick={handleSave} disabled={!choice || saving}>
            {saving ? <><Loader2 size={18} className="spin" aria-hidden="true" /> Saving...</> : "Use this edition"}
          </button>
        </div>
      )}
    </section>
  );
}