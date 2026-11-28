import { describe, expect, it } from "vitest";
import { INITIAL_FORM, buildPayload, validateApplicationForm } from "./applicationForm.js";

const validForm = {
  ...INITIAL_FORM,
  name: "Sample Institute",
  institution_type: "government",
  state: "Karnataka",
  city: "Bengaluru",
  proposed_course: "Computer Science",
  course_level: "undergraduate",
  proposed_intake: "60",
};

describe("validateApplicationForm", () => {
  it("accepts a valid form", () => {
    expect(validateApplicationForm(validForm)).toEqual({});
  });

  it("requires every main field on an empty form", () => {
    const errors = validateApplicationForm(INITIAL_FORM);
    for (const field of ["name", "institution_type", "state", "city", "proposed_course", "course_level", "proposed_intake"]) {
      expect(errors[field]).toBeTruthy();
    }
  });

  it("rejects a name that is only spaces", () => {
    expect(validateApplicationForm({ ...validForm, name: "     " }).name).toBeTruthy();
  });

  it("rejects intake of 0, above 5000, decimals and text", () => {
    for (const bad of ["0", "5001", "60.5", "abc", "-4"]) {
      expect(validateApplicationForm({ ...validForm, proposed_intake: bad }).proposed_intake).toBeTruthy();
    }
  });

  it("accepts the intake boundaries 1 and 5000", () => {
    for (const ok of ["1", "5000"]) {
      expect(validateApplicationForm({ ...validForm, proposed_intake: ok }).proposed_intake).toBeUndefined();
    }
  });

  it("allows empty infrastructure fields", () => {
    expect(validateApplicationForm({ ...validForm, classrooms: "" })).toEqual({});
  });

  it("rejects negative, decimal (for whole-number fields) and non-numeric infrastructure", () => {
    expect(validateApplicationForm({ ...validForm, classrooms: "-3" }).classrooms).toBeTruthy();
    expect(validateApplicationForm({ ...validForm, laboratories: "2.5" }).laboratories).toBeTruthy();
    expect(validateApplicationForm({ ...validForm, faculty_count: "lots" }).faculty_count).toBeTruthy();
  });

  it("allows decimals in built-up area", () => {
    expect(validateApplicationForm({ ...validForm, built_up_area_sqm: "1250.5" })).toEqual({});
  });
});

describe("buildPayload", () => {
  it("builds the backend request body and trims text", () => {
    const payload = buildPayload({ ...validForm, name: "  Sample Institute  ", has_existing_aicte_approval: "yes" });
    expect(payload.institution.name).toBe("Sample Institute");
    expect(payload.institution.has_existing_aicte_approval).toBe(true);
    expect(payload.proposed_intake).toBe(60);
  });

  it("sends null for infrastructure and handbook when left empty", () => {
    const payload = buildPayload(validForm);
    expect(payload.infrastructure_details).toBeNull();
    expect(payload.handbook_source_id).toBeNull();
  });

  it("converts infrastructure and handbook to numbers and skips empty ones", () => {
    const payload = buildPayload({ ...validForm, classrooms: "10", notes: "Two labs shared", handbook_source_id: "3" });
    expect(payload.infrastructure_details).toEqual({ classrooms: 10, notes: "Two labs shared" });
    expect(payload.handbook_source_id).toBe(3);
  });
});