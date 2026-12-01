import { describe, expect, it } from "vitest";
import { describeApplicability, formatDateTime, formatInr, formatSource } from "./format.js";

describe("formatInr", () => {
  it("formats rupees with Indian digit grouping", () => {
    expect(formatInr(2100.5)).toBe("₹2,100.50");
    expect(formatInr(1234567)).toBe("₹12,34,567.00");
    expect(formatInr(0)).toBe("₹0.00");
  });
});

describe("formatSource", () => {
  it("combines section and page", () => {
    expect(formatSource({ section_ref: "Section 1.1", page_number: 12 })).toBe("Section 1.1, page 12");
  });
  it("handles partial and missing references", () => {
    expect(formatSource({ section_ref: "Section 1.1", page_number: null })).toBe("Section 1.1");
    expect(formatSource({ section_ref: null, page_number: 7 })).toBe("Page 7");
    expect(formatSource({ section_ref: null, page_number: null })).toBeNull();
  });
});

describe("describeApplicability", () => {
  it("says all applications when there are no conditions", () => {
    expect(describeApplicability({})).toEqual(["All applications"]);
    expect(describeApplicability(null)).toEqual(["All applications"]);
    expect(describeApplicability({ course_levels: [] })).toEqual(["All applications"]);
  });
  it("lists each condition with readable labels", () => {
    const result = describeApplicability({
      institution_types: ["government", "government_aided"],
      course_levels: ["diploma"],
    });
    expect(result).toEqual(["Institution type: Government, Government-aided", "Course level: Diploma"]);
  });
});

describe("formatDateTime", () => {
  it("treats a time without timezone as UTC", () => {
    expect(formatDateTime("2026-01-15T00:00:00")).toBe(formatDateTime("2026-01-15T00:00:00Z"));
  });
  it("respects an explicit offset", () => {
    expect(formatDateTime("2026-01-15T05:30:00+05:30")).toBe(formatDateTime("2026-01-15T00:00:00Z"));
  });
});

describe("describeApplicability with approval status and attributes", () => {
  it("describes existing approval", () => {
    expect(describeApplicability({ existing_approval: true })).toEqual(["Institutions with existing AICTE approval"]);
    expect(describeApplicability({ existing_approval: false })).toEqual(["Institutions without existing AICTE approval"]);
  });

  it("describes any-of and none-of attributes in plain words", () => {
    const result = describeApplicability({
      any_of_attributes: ["government", "women_only"],
      none_of_attributes: ["special_region"],
    });
    expect(result).toEqual([
      "Institution is any of: Government; Set up exclusively for women",
      "Institution is none of: Set up in J&K, Leh & Ladakh or a North Eastern state",
    ]);
  });

  it("treats existing_approval null as no restriction", () => {
    expect(describeApplicability({ existing_approval: null })).toEqual(["All applications"]);
  });
});

describe("describeApplicability with programme groups", () => {
  it("names the programme groups in plain words", () => {
    expect(describeApplicability({ programme_groups: ["engineering_and_technology"] })).toEqual([
      "Programme group: Engineering and Technology",
    ]);
    expect(describeApplicability({ programme_groups: ["management", "computer_applications"] })).toEqual([
      "Programme group: Management, Computer Applications",
    ]);
  });

  it("combines with the other conditions", () => {
    expect(describeApplicability({ programme_groups: ["design"], course_levels: ["diploma"] })).toEqual([
      "Course level: Diploma",
      "Programme group: Design",
    ]);
  });
});