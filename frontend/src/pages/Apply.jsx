import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { AlertCircle, Loader2 } from "lucide-react";
import FormField from "../components/FormField.jsx";
import {
  APPLICATION_CATEGORIES, COURSE_LEVELS, INSTITUTION_TYPES, PROGRAMME_GROUPS,
} from "../constants/options.js";
import { ApiError, createApplication, getHandbooks } from "../services/api.js";
import {
  FIELD_ORDER, INFRA_FIELDS, INITIAL_FORM, INSTITUTION_FLAGS, buildPayload, validateApplicationForm,
} from "../utils/applicationForm.js";

export default function Apply() {
  const navigate = useNavigate();
  const [form, setForm] = useState(INITIAL_FORM);
  const [errors, setErrors] = useState({});
  const [submitError, setSubmitError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [handbooks, setHandbooks] = useState({ status: "loading", items: [] });

  // Load the handbook editions for the dropdown.
  useEffect(() => {
    getHandbooks()
      .then((items) => setHandbooks({ status: "ok", items }))
      .catch(() => setHandbooks({ status: "error", items: [] }));
  }, []);

  function handleChange(event) {
    const { name, value } = event.target;
    setForm((previous) => ({ ...previous, [name]: value }));
    if (errors[name]) {
      setErrors((previous) => {
        const next = { ...previous };
        delete next[name];
        return next;
      });
    }
  }

  // Checkboxes are stored as "yes"/"no" like the rest of the form.
  function handleToggle(event) {
    const { name, checked } = event.target;
    setForm((previous) => ({ ...previous, [name]: checked ? "yes" : "no" }));
  }

  // Props every input shares: its id, value, change handler and accessibility links.
  function inputProps(name) {
    const describedBy = [errors[name] && `${name}-error`, `${name}-hint`].filter(Boolean).join(" ");
    return {
      id: name,
      name,
      value: form[name],
      onChange: handleChange,
      "aria-invalid": errors[name] ? "true" : undefined,
      "aria-describedby": describedBy || undefined,
    };
  }

  function focusFirstError(found) {
    const first = FIELD_ORDER.find((name) => found[name]);
    if (first) document.getElementById(first)?.focus();
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setSubmitError("");

    const found = validateApplicationForm(form);
    setErrors(found);
    if (Object.keys(found).length > 0) {
      setSubmitError("Please correct the highlighted fields.");
      focusFirstError(found);
      return;
    }

    setSubmitting(true);
    try {
      const created = await createApplication(buildPayload(form));
      navigate(`/applications/${created.id}`);
    } catch (error) {
      if (error instanceof ApiError) {
        setErrors(error.fieldErrors);
        setSubmitError(error.message);
        focusFirstError(error.fieldErrors);
      } else {
        setSubmitError("Something went wrong. Please try again.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="container form-page">
      <h1>Start your application</h1>
      <p className="lead">
        Tell us about your institution and the course you want to introduce. Fields marked
        <span className="required"> *</span> are required.
      </p>

      {submitError && (
        <div className="alert alert-error" role="alert">
          <AlertCircle size={20} aria-hidden="true" />
          <span>{submitError}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} noValidate>
        <fieldset className="card form-section">
          <legend>Institution</legend>
          <FormField id="name" label="Institution name" required error={errors.name}>
            <input type="text" autoComplete="organization" {...inputProps("name")} />
          </FormField>
          <FormField id="institution_type" label="Institution type" required error={errors.institution_type}>
            <select {...inputProps("institution_type")}>
              <option value="">Select type</option>
              {INSTITUTION_TYPES.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
            </select>
          </FormField>
          <div className="grid-2">
            <FormField id="state" label="State" required error={errors.state}>
              <input type="text" {...inputProps("state")} />
            </FormField>
            <FormField id="city" label="City" required error={errors.city}>
              <input type="text" {...inputProps("city")} />
            </FormField>
          </div>
          <div className="field">
            <span className="field-label" id="approval-label">Existing AICTE approval</span>
            <div className="radio-row" role="radiogroup" aria-labelledby="approval-label">
              <label className="radio">
                <input type="radio" name="has_existing_aicte_approval" value="yes"
                  checked={form.has_existing_aicte_approval === "yes"} onChange={handleChange} /> Yes
              </label>
              <label className="radio">
                <input type="radio" name="has_existing_aicte_approval" value="no"
                  checked={form.has_existing_aicte_approval === "no"} onChange={handleChange} /> No
              </label>
            </div>
          </div>
          <fieldset className="checkbox-group">
            <legend>Does any of this describe your institution?</legend>
            <p className="field-hint">The handbook charges different fees for these, so they change your fee estimate. Tick all that apply.</p>
            {INSTITUTION_FLAGS.map((flag) => (
              <label key={flag.name} className="checkbox">
                <input type="checkbox" name={flag.name} checked={form[flag.name] === "yes"} onChange={handleToggle} /> {flag.label}
              </label>
            ))}
          </fieldset>
        </fieldset>

        <fieldset className="card form-section">
          <legend>Proposed course</legend>
          <FormField id="proposed_course" label="Course name" required error={errors.proposed_course}>
            <input type="text" {...inputProps("proposed_course")} />
          </FormField>
          <FormField id="programme_group" label="Programme group" required
            hint="The handbook's land, library and faculty norms depend on this. Choose the group your course belongs to."
            error={errors.programme_group}>
            <select {...inputProps("programme_group")}>
              <option value="">Select group</option>
              {PROGRAMME_GROUPS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
            </select>
          </FormField>
          <div className="grid-2">
            <FormField id="course_level" label="Course level" required error={errors.course_level}>
              <select {...inputProps("course_level")}>
                <option value="">Select level</option>
                {COURSE_LEVELS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
              </select>
            </FormField>
            <FormField id="category" label="Application category" required error={errors.category}>
              <select {...inputProps("category")}>
                {APPLICATION_CATEGORIES.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
              </select>
            </FormField>
          </div>
          <FormField id="proposed_intake" label="Proposed intake (seats)" required
            hint="A whole number between 1 and 5000." error={errors.proposed_intake}>
            <input type="number" inputMode="numeric" min="1" max="5000" step="1" {...inputProps("proposed_intake")} />
          </FormField>
        </fieldset>

        <fieldset className="card form-section">
          <legend>Existing infrastructure (optional)</legend>
          <p className="section-help">Enter what your institution currently has. Leave blank anything you are unsure about.</p>
          <div className="grid-2">
            {INFRA_FIELDS.map((field) => (
              <FormField key={field.name} id={field.name} label={field.label} error={errors[field.name]}>
                <input type="number" inputMode="decimal" min="0" step={field.integer ? "1" : "any"} {...inputProps(field.name)} />
              </FormField>
            ))}
          </div>
          <FormField id="notes" label="Additional notes" error={errors.notes}>
            <textarea rows="3" maxLength={1000} {...inputProps("notes")} />
          </FormField>
        </fieldset>

        <fieldset className="card form-section">
          <legend>Handbook edition</legend>
          <FormField id="handbook_source_id" label="Applicable AICTE handbook edition"
            hint={
              handbooks.status === "loading" ? "Loading editions..."
              : handbooks.status === "error" ? "Could not load handbook editions. You can choose one later."
              : handbooks.items.length === 0 ? "No handbook editions have been added yet. You can continue and choose one later."
              : "Requirements and fees are matched only to the edition you choose."
            }
            error={errors.handbook_source_id}>
            <select {...inputProps("handbook_source_id")} disabled={handbooks.items.length === 0}>
              <option value="">Select later</option>
              {handbooks.items.map((h) => (
                <option key={h.id} value={h.id}>
                  {h.edition_name}{h.academic_year ? ` (${h.academic_year})` : ""}{h.is_official ? "" : " - unofficial source"}
                </option>
              ))}
            </select>
          </FormField>
        </fieldset>

        <div className="form-actions">
          <button type="submit" className="btn btn-primary" disabled={submitting}>
            {submitting ? <><Loader2 size={18} className="spin" aria-hidden="true" /> Saving...</> : "Create application"}
          </button>
        </div>
      </form>
    </div>
  );
}