import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { AlertCircle, Loader2 } from "lucide-react";
import {
  APPLICATION_CATEGORIES, COURSE_LEVELS, INSTITUTION_TYPES, labelFor,
} from "../constants/options.js";
import { getApplication } from "../services/api.js";

// First version of the dashboard. Requirements, checklists and fees are added in Phase 3c.
export default function ApplicationDashboard() {
  const { id } = useParams();
  const [state, setState] = useState({ status: "loading" });

  useEffect(() => {
    let cancelled = false;
    setState({ status: "loading" });
    getApplication(id)
      .then((data) => { if (!cancelled) setState({ status: "ok", data }); })
      .catch((error) => { if (!cancelled) setState({ status: "error", message: error.message }); });
    return () => { cancelled = true; };
  }, [id]);

  if (state.status === "loading") {
    return (
      <div className="container page-simple">
        <p><Loader2 size={18} className="spin" aria-hidden="true" /> Loading application...</p>
      </div>
    );
  }

  if (state.status === "error") {
    return (
      <div className="container page-simple">
        <div className="alert alert-error" role="alert">
          <AlertCircle size={20} aria-hidden="true" /> <span>{state.message}</span>
        </div>
        <Link to="/apply" className="btn btn-primary">Start a new application</Link>
      </div>
    );
  }

  const app = state.data;
  const rows = [
    ["Institution", app.institution.name],
    ["Type", labelFor(INSTITUTION_TYPES, app.institution.institution_type)],
    ["Location", `${app.institution.city}, ${app.institution.state}`],
    ["Existing AICTE approval", app.institution.has_existing_aicte_approval ? "Yes" : "No"],
    ["Proposed course", app.proposed_course],
    ["Course level", labelFor(COURSE_LEVELS, app.course_level)],
    ["Category", labelFor(APPLICATION_CATEGORIES, app.category)],
    ["Proposed intake", app.proposed_intake],
    ["Handbook edition", app.handbook_source_id ? `Edition #${app.handbook_source_id}` : "Not selected yet"],
  ];

  return (
    <div className="container page-simple">
      <p className="eyebrow">Application #{app.id}</p>
      <h1>{app.proposed_course}</h1>
      <p className="lead">{app.institution.name}</p>

      <div className="card">
        <h2 className="card-title">Application details</h2>
        <dl className="summary-list">
          {rows.map(([term, value]) => (
            <div key={term} className="summary-row">
              <dt>{term}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        </dl>
      </div>

      <p className="section-help">
        Requirements, checklists and fee estimates will appear here in the next step.
      </p>
    </div>
  );
}