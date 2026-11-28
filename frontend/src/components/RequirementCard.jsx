import { REQUIREMENT_CATEGORIES, labelFor } from "../constants/options.js";
import { describeApplicability, formatSource } from "../utils/format.js";
import VerificationBadge from "./VerificationBadge.jsx";

export default function RequirementCard({ requirement }) {
  const source = formatSource(requirement);
  return (
    <article className="req-card">
      <header className="req-head">
        <h3>{requirement.title}</h3>
        <VerificationBadge verified={requirement.verified} />
      </header>
      <p className="req-category">{labelFor(REQUIREMENT_CATEGORIES, requirement.category)}</p>
      <p>{requirement.explanation}</p>
      <dl className="req-meta">
        <div><dt>Applies to</dt><dd>{describeApplicability(requirement.applicability).join("; ")}</dd></div>
        <div><dt>Handbook reference</dt><dd>{source ?? "No handbook reference yet"}</dd></div>
        {requirement.verified && requirement.verified_on && (
          <div><dt>Verified on</dt><dd>{requirement.verified_on}</dd></div>
        )}
      </dl>
    </article>
  );
}