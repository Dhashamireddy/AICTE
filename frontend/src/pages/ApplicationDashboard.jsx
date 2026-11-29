import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { AlertCircle, Loader2 } from "lucide-react";
import ChecklistPanel from "../components/dashboard/ChecklistPanel.jsx";
import FeesPanel from "../components/dashboard/FeesPanel.jsx";
import HandbookPicker from "../components/dashboard/HandbookPicker.jsx";
import OverviewPanel from "../components/dashboard/OverviewPanel.jsx";
import RequirementsPanel from "../components/dashboard/RequirementsPanel.jsx";
import { APPLICATION_STATUSES, labelFor } from "../constants/options.js";
import { useAsync } from "../hooks/useAsync.js";
import { getApplication, getChecklist } from "../services/api.js";

const SECTIONS = [
  { id: "overview", label: "Overview" },
  { id: "requirements", label: "Requirements" },
  { id: "checklist", label: "Checklists" },
  { id: "fees", label: "Fees" },
];

export default function ApplicationDashboard() {
  const { id } = useParams();
  const [section, setSection] = useState("overview");
  const application = useAsync(() => getApplication(id), [id]);
  const app = application.data;
  const hasHandbook = Boolean(app?.handbook_source_id);

  // The checklist is loaded here because both Overview and Checklists show its progress.
  const checklist = useAsync(
    () => (hasHandbook ? getChecklist(id) : Promise.resolve(null)),
    [id, hasHandbook]
  );

  if (!app && application.status === "loading") {
    return (
      <div className="container page-simple">
        <p><Loader2 size={18} className="spin" aria-hidden="true" /> Loading application...</p>
      </div>
    );
  }

  if (!app) {
    return (
      <div className="container page-simple">
        <div className="alert alert-error" role="alert">
          <AlertCircle size={20} aria-hidden="true" /> <span>{application.error.message}</span>
        </div>
        <Link to="/apply" className="btn btn-primary">Start a new application</Link>
      </div>
    );
  }

  return (
    <div className="container dashboard">
      <p className="eyebrow">
        Application #{app.id} &middot; {labelFor(APPLICATION_STATUSES, app.status)}
      </p>
      <h1>{app.proposed_course}</h1>
      <p className="lead">{app.institution.name}</p>

      {!hasHandbook && <HandbookPicker applicationId={app.id} onSelected={application.reload} />}

      <nav className="dash-nav" aria-label="Application sections">
        {SECTIONS.map((s) => (
          <button key={s.id} type="button" className="dash-tab"
            aria-current={section === s.id ? "page" : undefined}
            onClick={() => setSection(s.id)}>
            {s.label}
          </button>
        ))}
      </nav>

      <div className="dash-panel">
        {section === "overview" && <OverviewPanel application={app} checklist={checklist.data} onNavigate={setSection} />}
        {section === "requirements" && <RequirementsPanel applicationId={app.id} hasHandbook={hasHandbook} />}
        {section === "checklist" && <ChecklistPanel applicationId={app.id} hasHandbook={hasHandbook} checklist={checklist} />}
        {section === "fees" && <FeesPanel applicationId={app.id} hasHandbook={hasHandbook} />}
      </div>

      <p className="disclaimer-note">
        Academic assistance prototype. This guidance is not an official AICTE decision.
      </p>
    </div>
  );
}