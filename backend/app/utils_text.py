"""Plain-English descriptions of conditions, for review sheets and reports."""
from app.schemas.requirement import ApplicabilityConditions

ATTRIBUTE_TEXT = {
    "government": "Government",
    "central_or_state_university": "Central / State University",
    "special_region": "set up in J&K, Leh & Ladakh or a North Eastern state",
    "women_only": "set up exclusively for women",
    "pwbd_only": "set up for persons with benchmark disabilities (PwBD)",
}


def describe_conditions(conditions: ApplicabilityConditions) -> list[str]:
    parts = []
    if conditions.existing_approval is True:
        parts.append("institution WITH existing AICTE approval")
    if conditions.existing_approval is False:
        parts.append("institution WITHOUT existing AICTE approval")
    if conditions.institution_types:
        parts.append("institution type is " + " or ".join(t.value for t in conditions.institution_types))
    if conditions.course_levels:
        parts.append("course level is " + " or ".join(l.value for l in conditions.course_levels))
    if conditions.categories:
        parts.append("application category is " + " or ".join(c.value for c in conditions.categories))
    if conditions.programme_groups:
        parts.append("programme group is " + " or ".join(g.value for g in conditions.programme_groups))
    if conditions.any_of_attributes:
        parts.append("institution is ANY of: " + "; ".join(ATTRIBUTE_TEXT[a.value] for a in conditions.any_of_attributes))
    if conditions.none_of_attributes:
        parts.append("institution is NONE of: " + "; ".join(ATTRIBUTE_TEXT[a.value] for a in conditions.none_of_attributes))
    return parts or ["all applications"]