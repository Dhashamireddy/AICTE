import {
  APPLICATION_CATEGORIES, COURSE_LEVELS, INSTITUTION_ATTRIBUTES, INSTITUTION_TYPES, PROGRAMME_GROUPS, labelFor,
} from "../constants/options.js";

const inr = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" });

/** 2100.5 -> "₹2,100.50" */
export function formatInr(amount) {
  return inr.format(amount);
}

/** Shows where a requirement or fee comes from, or null if no reference is stored. */
export function formatSource({ section_ref: section, page_number: page }) {
  if (section && page) return `${section}, page ${page}`;
  if (section) return section;
  if (page) return `Page ${page}`;
  return null;
}

/** Turns stored conditions into readable sentences. No conditions = applies to everyone. */
export function describeApplicability(applicability) {
  const rules = [
    ["institution_types", "Institution type", INSTITUTION_TYPES],
    ["course_levels", "Course level", COURSE_LEVELS],
    ["categories", "Application category", APPLICATION_CATEGORIES],
    ["programme_groups", "Programme group", PROGRAMME_GROUPS],
  ];
  const parts = [];
  for (const [key, label, options] of rules) {
    const values = applicability?.[key] ?? [];
    if (values.length > 0) {
      parts.push(`${label}: ${values.map((v) => labelFor(options, v)).join(", ")}`);
    }
  }
  if (applicability?.existing_approval === true) parts.push("Institutions with existing AICTE approval");
  if (applicability?.existing_approval === false) parts.push("Institutions without existing AICTE approval");
  const attributeList = (values) => values.map((v) => labelFor(INSTITUTION_ATTRIBUTES, v)).join("; ");
  const anyOf = applicability?.any_of_attributes ?? [];
  const noneOf = applicability?.none_of_attributes ?? [];
  if (anyOf.length > 0) parts.push(`Institution is any of: ${attributeList(anyOf)}`);
  if (noneOf.length > 0) parts.push(`Institution is none of: ${attributeList(noneOf)}`);
  return parts.length > 0 ? parts : ["All applications"];
}

/** The backend sends UTC times without a "Z". Without it the browser reads them as local time. */
export function formatDateTime(isoString) {
  const hasTimezone = /(Z|[+-]\d{2}:\d{2})$/.test(isoString);
  const date = new Date(hasTimezone ? isoString : `${isoString}Z`);
  return date.toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" });
}