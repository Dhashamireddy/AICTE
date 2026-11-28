// Choices for dropdowns. The `value` must match the backend enums exactly.
// NOTE: these are application-level choices, not official AICTE categories.

export const INSTITUTION_TYPES = [
  { value: "government", label: "Government" },
  { value: "government_aided", label: "Government-aided" },
  { value: "private_self_financing", label: "Private (self-financing)" },
  { value: "university_department", label: "University department" },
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