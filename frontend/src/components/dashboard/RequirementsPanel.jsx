import { AlertCircle, AlertTriangle, Loader2 } from "lucide-react";
import RequirementCard from "../RequirementCard.jsx";
import { REQUIREMENT_CATEGORIES } from "../../constants/options.js";
import { useAsync } from "../../hooks/useAsync.js";
import { getApplicableRequirements } from "../../services/api.js";

// Display only: takes a list of requirements, groups them by category.
export function RequirementsView({ requirements }) {
  if (requirements.length === 0) {
    return <p className="empty-state">No requirements are stored for this handbook edition and application yet.</p>;
  }
  const unverified = requirements.filter((r) => !r.verified).length;

  return (
    <>
      {unverified > 0 && (
        <div className="alert alert-warn" role="status">
          <AlertTriangle size={20} aria-hidden="true" />
          <span>
            {unverified} of {requirements.length} requirements are not yet verified against the
            official handbook. Check them before relying on them.
          </span>
        </div>
      )}
      {REQUIREMENT_CATEGORIES.map(({ value, label }) => {
        const group = requirements.filter((r) => r.category === value);
        if (group.length === 0) return null;
        return (
          <section key={value} className="req-group" aria-labelledby={`group-${value}`}>
            <h3 id={`group-${value}`} className="group-title">{label}</h3>
            {group.map((r) => <RequirementCard key={r.id} requirement={r} />)}
          </section>
        );
      })}
    </>
  );
}

export default function RequirementsPanel({ applicationId, hasHandbook }) {
  const result = useAsync(
    () => (hasHandbook ? getApplicableRequirements(applicationId) : Promise.resolve(null)),
    [applicationId, hasHandbook]
  );

  if (!hasHandbook) return <p className="empty-state">Choose a handbook edition to see applicable requirements.</p>;
  if (result.status === "error") {
    return <div className="alert alert-error" role="alert"><AlertCircle size={20} aria-hidden="true" /><span>{result.error.message}</span></div>;
  }
  if (!result.data) return <p><Loader2 size={18} className="spin" aria-hidden="true" /> Loading requirements...</p>;
  return <RequirementsView requirements={result.data} />;
}