import {
  APPLICATION_CATEGORIES, COURSE_LEVELS, INSTITUTION_TYPES, PROGRAMME_GROUPS, labelFor,
} from "../../constants/options.js";
import { INSTITUTION_FLAGS } from "../../utils/applicationForm.js";
import ProgressBar from "../ProgressBar.jsx";

export default function OverviewPanel({ application, checklist, onNavigate }) {
  const summary = checklist?.summary;
  const characteristics = INSTITUTION_FLAGS.filter((flag) => application.institution[flag.name]).map((flag) => flag.label);
  const rows = [
    ["Institution", application.institution.name],
    ["Type", labelFor(INSTITUTION_TYPES, application.institution.institution_type)],
    ["Location", `${application.institution.city}, ${application.institution.state}`],
    ["Existing AICTE approval", application.institution.has_existing_aicte_approval ? "Yes" : "No"],
    ["Special characteristics", characteristics.length > 0 ? characteristics.join("; ") : "None"],
    ["Proposed course", application.proposed_course],
    [
      "Programme group",
      application.programme_group
        ? labelFor(PROGRAMME_GROUPS, application.programme_group)
        : "Not set (application made before this question existed)",
    ],
    ["Course level", labelFor(COURSE_LEVELS, application.course_level)],
    ["Category", labelFor(APPLICATION_CATEGORIES, application.category)],
    ["Proposed intake", application.proposed_intake],
    ["Handbook edition", application.handbook_source_id ? `Edition #${application.handbook_source_id}` : "Not selected yet"],
  ];

  return (
    <div className="overview-grid">
      <section className="card" aria-labelledby="details-heading">
        <h2 id="details-heading" className="card-title">Application details</h2>
        <dl className="summary-list">
          {rows.map(([term, value]) => (
            <div key={term} className="summary-row"><dt>{term}</dt><dd>{value}</dd></div>
          ))}
        </dl>
      </section>

      <section className="card" aria-labelledby="progress-heading">
        <h2 id="progress-heading" className="card-title">Checklist progress</h2>
        {summary && summary.total > 0 ? (
          <>
            <p className="big-number">{summary.percent_complete}%</p>
            <ProgressBar percent={summary.percent_complete} label="Checklist progress" />
            <p className="section-help">
              {summary.done} of {summary.total} items done, {summary.in_progress} in progress, {summary.pending} pending.
            </p>
          </>
        ) : (
          <p className="section-help">
            {application.handbook_source_id
              ? "Your checklist has not been generated yet."
              : "Choose a handbook edition to start."}
          </p>
        )}
        {application.handbook_source_id && (
          <button type="button" className="btn btn-secondary" onClick={() => onNavigate("checklist")}>
            Open checklists
          </button>
        )}
      </section>
    </div>
  );
}