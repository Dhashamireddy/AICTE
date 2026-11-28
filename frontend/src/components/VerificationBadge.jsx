import { AlertTriangle, CheckCircle2 } from "lucide-react";

// Shows whether information has been checked against the official handbook.
export default function VerificationBadge({ verified }) {
  if (verified) {
    return <span className="vbadge vbadge-ok"><CheckCircle2 size={14} aria-hidden="true" /> Verified</span>;
  }
  return <span className="vbadge vbadge-warn"><AlertTriangle size={14} aria-hidden="true" /> Unverified</span>;
}