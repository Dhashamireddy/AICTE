// Everything about the application form that is NOT drawing the screen:
// starting values, validation rules and building the request body.
// Keeping it separate lets us test it without a browser.

// The limits below must match the backend (backend/app/schemas/application.py).
export const INFRA_FIELDS = [
  { name: "classrooms", label: "Classrooms", integer: true, max: 10000 },
  { name: "laboratories", label: "Laboratories", integer: true, max: 10000 },
  { name: "faculty_count", label: "Faculty members", integer: true, max: 100000 },
  { name: "library_books", label: "Library books", integer: true, max: 100000000 },
  { name: "built_up_area_sqm", label: "Built-up area (sq. m)", integer: false, max: 100000000 },
];

// Yes/no characteristics that decide which fees apply (handbook Tables 1.1 and 2.1).
export const INSTITUTION_FLAGS = [
  { name: "in_special_region", label: "Set up in J&K, Leh & Ladakh or a North Eastern state" },
  { name: "exclusively_for_women", label: "Set up exclusively for women" },
  { name: "exclusively_for_pwbd", label: "Set up for persons with benchmark disabilities (PwBD)" },
];

export const INITIAL_FORM = {
  name: "",
  institution_type: "",
  state: "",
  city: "",
  has_existing_aicte_approval: "no",
  in_special_region: "no",
  exclusively_for_women: "no",
  exclusively_for_pwbd: "no",
  proposed_course: "",
  programme_group: "",
  course_level: "",
  category: "new_course",
  proposed_intake: "",
  classrooms: "",
  laboratories: "",
  faculty_count: "",
  library_books: "",
  built_up_area_sqm: "",
  notes: "",
  handbook_source_id: "",
};

// Order of fields on screen, used to focus the first one with an error.
export const FIELD_ORDER = [
  "name", "institution_type", "state", "city",
  "proposed_course", "programme_group", "course_level", "category", "proposed_intake",
  ...INFRA_FIELDS.map((f) => f.name), "notes", "handbook_source_id",
];

function checkText(value, label, min, max) {
  const text = value.trim();
  if (text.length < min) return `${label} must be at least ${min} characters.`;
  if (text.length > max) return `${label} must be at most ${max} characters.`;
  return null;
}

/** Returns an object of errors keyed by field name. Empty object = form is valid. */
export function validateApplicationForm(form) {
  const errors = {};

  const textRules = [
    ["name", "Institution name", 3, 200],
    ["state", "State", 2, 80],
    ["city", "City", 2, 80],
    ["proposed_course", "Proposed course", 2, 200],
  ];
  for (const [field, label, min, max] of textRules) {
    const problem = checkText(form[field], label, min, max);
    if (problem) errors[field] = problem;
  }

  if (!form.institution_type) errors.institution_type = "Select an institution type.";
  if (!form.programme_group) errors.programme_group = "Select a programme group.";
  if (!form.course_level) errors.course_level = "Select a course level.";
  if (!form.category) errors.category = "Select an application category.";

  const intakeText = form.proposed_intake.trim();
  const intake = Number(intakeText);
  if (intakeText === "") {
    errors.proposed_intake = "Enter the proposed intake.";
  } else if (!Number.isInteger(intake)) {
    errors.proposed_intake = "Intake must be a whole number.";
  } else if (intake < 1 || intake > 5000) {
    errors.proposed_intake = "Intake must be between 1 and 5000.";
  }

  for (const field of INFRA_FIELDS) {
    const text = form[field.name].trim();
    if (text === "") continue; // optional
    const number = Number(text);
    if (Number.isNaN(number)) {
      errors[field.name] = `${field.label} must be a number.`;
    } else if (number < 0) {
      errors[field.name] = `${field.label} cannot be negative.`;
    } else if (field.integer && !Number.isInteger(number)) {
      errors[field.name] = `${field.label} must be a whole number.`;
    } else if (number > field.max) {
      errors[field.name] = `${field.label} is too large.`;
    }
  }

  if (form.notes.length > 1000) errors.notes = "Notes must be at most 1000 characters.";

  return errors;
}

/** Converts the form (all strings) into the JSON body the backend expects. */
export function buildPayload(form) {
  const infrastructure = {};
  for (const field of INFRA_FIELDS) {
    const text = form[field.name].trim();
    if (text !== "") infrastructure[field.name] = Number(text);
  }
  if (form.notes.trim() !== "") infrastructure.notes = form.notes.trim();

  return {
    institution: {
      name: form.name.trim(),
      institution_type: form.institution_type,
      state: form.state.trim(),
      city: form.city.trim(),
      has_existing_aicte_approval: form.has_existing_aicte_approval === "yes",
      in_special_region: form.in_special_region === "yes",
      exclusively_for_women: form.exclusively_for_women === "yes",
      exclusively_for_pwbd: form.exclusively_for_pwbd === "yes",
    },
    proposed_course: form.proposed_course.trim(),
    course_level: form.course_level,
    programme_group: form.programme_group,
    category: form.category,
    proposed_intake: Number(form.proposed_intake),
    infrastructure_details: Object.keys(infrastructure).length > 0 ? infrastructure : null,
    handbook_source_id: form.handbook_source_id ? Number(form.handbook_source_id) : null,
  };
}