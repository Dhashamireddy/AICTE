// Choices for dropdowns. The `value` must match the backend enums exactly.
// NOTE: these are application-level choices, not official AICTE categories.

export const INSTITUTION_TYPES = [
  { value: "government", label: "Government" },
  { value: "government_aided", label: "Government-aided" },
  { value: "private_self_financing", label: "Private (self-financing)" },
  { value: "central_or_state_university", label: "Central / State University" },
  { value: "other", label: "Other" },
];

export const COURSE_LEVELS = [
  { value: "diploma", label: "Diploma" },
  { value: "undergraduate", label: "Undergraduate" },
  { value: "postgraduate", label: "Postgraduate" },
];

export const APPLICATION_CATEGORIES = [
  { value: "new_course", label: "New course" },
  { value: "increase_intake", label: "Increase in intake" },
];

/** Turns a stored value like "government_aided" into its label. Falls back to the value itself. */
export function labelFor(options, value) {
  return options.find((option) => option.value === value)?.label ?? value;
}


export const REQUIREMENT_CATEGORIES = [
  { value: "classrooms", label: "Classrooms" },
  { value: "laboratories", label: "Laboratories" },
  { value: "library", label: "Library" },
  { value: "faculty", label: "Faculty" },
  { value: "equipment", label: "Equipment" },
  { value: "other_infrastructure", label: "Other infrastructure" },
  { value: "documentation", label: "Documentation" },
  { value: "eligibility", label: "Eligibility" },
];

export const CHECKLIST_STATUSES = [
  { value: "pending", label: "Pending" },
  { value: "in_progress", label: "In progress" },
  { value: "done", label: "Done" },
];

export const APPLICATION_STATUSES = [
  { value: "draft", label: "Draft" },
  { value: "in_progress", label: "In progress" },
  { value: "completed", label: "Completed" },
];

export const FEE_BASIS = [
  { value: "fixed", label: "Fixed amount" },
  { value: "per_intake_seat", label: "Per intake seat" },
];


// Facts about an institution that fee and requirement conditions can test.
export const INSTITUTION_ATTRIBUTES = [
  { value: "government", label: "Government" },
  { value: "central_or_state_university", label: "Central / State University" },
  { value: "special_region", label: "Set up in J&K, Leh & Ladakh or a North Eastern state" },
  { value: "women_only", label: "Set up exclusively for women" },
  { value: "pwbd_only", label: "Set up for persons with benchmark disabilities (PwBD)" },
];