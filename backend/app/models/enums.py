"""Allowed values for fields with a fixed set of choices.

NOTE: These are application-level choices for the form. They are NOT official AICTE
categories. Once we load the real handbook, we will reconcile them with its terminology.
"""
from enum import Enum


class InstitutionType(str, Enum):
    GOVERNMENT = "government"
    GOVERNMENT_AIDED = "government_aided"
    PRIVATE_SELF_FINANCING = "private_self_financing"
    CENTRAL_OR_STATE_UNIVERSITY = "central_or_state_university"
    OTHER = "other"


class CourseLevel(str, Enum):
    DIPLOMA = "diploma"
    UNDERGRADUATE = "undergraduate"
    POSTGRADUATE = "postgraduate"


class ApplicationCategory(str, Enum):
    NEW_COURSE = "new_course"
    INCREASE_INTAKE = "increase_intake"


class ApplicationStatus(str, Enum):
    DRAFT = "draft"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


def values(enum_cls) -> str:
    """Turns an Enum into a quoted list for SQL CHECK constraints: 'a','b','c'"""
    return ",".join(f"'{member.value}'" for member in enum_cls)





class RequirementCategory(str, Enum):
    CLASSROOMS = "classrooms"
    LABORATORIES = "laboratories"
    LIBRARY = "library"
    FACULTY = "faculty"
    EQUIPMENT = "equipment"
    OTHER_INFRASTRUCTURE = "other_infrastructure"
    DOCUMENTATION = "documentation"
    ELIGIBILITY = "eligibility"


class ChecklistStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    DONE = "done"


_INFRASTRUCTURE = {
    RequirementCategory.CLASSROOMS,
    RequirementCategory.LABORATORIES,
    RequirementCategory.LIBRARY,
    RequirementCategory.FACULTY,
    RequirementCategory.EQUIPMENT,
    RequirementCategory.OTHER_INFRASTRUCTURE,
}


def checklist_type(category: str) -> str | None:
    """Which checklist a requirement belongs to: 'infrastructure', 'document' or None.

    Eligibility requirements are shown as requirements but are not tickable checklist items.
    """
    cat = RequirementCategory(category)
    if cat in _INFRASTRUCTURE:
        return "infrastructure"
    if cat == RequirementCategory.DOCUMENTATION:
        return "document"
    return None



class FeeCalculationType(str, Enum):
    FIXED = "fixed"                      # one flat amount
    PER_INTAKE_SEAT = "per_intake_seat"  # amount x proposed intake



class InstitutionAttribute(str, Enum):
    """Facts about an institution that the handbook's fee tables and rules depend on.

    Some come from the institution type, others from yes/no answers on the form.
    Used in requirement/fee conditions: any_of_attributes / none_of_attributes.
    """

    GOVERNMENT = "government"
    CENTRAL_OR_STATE_UNIVERSITY = "central_or_state_university"
    SPECIAL_REGION = "special_region"   # set up in J&K, Leh & Ladakh or a North Eastern state
    WOMEN_ONLY = "women_only"           # set up exclusively for women
    PWBD_ONLY = "pwbd_only"             # set up for persons with benchmark disabilities



class ProgrammeGroup(str, Enum):
    """The groups the handbook's Annexures 3, 4 and 5 use for land, library and faculty norms."""

    ENGINEERING_AND_TECHNOLOGY = "engineering_and_technology"
    PLANNING = "planning"
    APPLIED_ARTS_AND_CRAFTS = "applied_arts_and_crafts"
    DESIGN = "design"
    HOTEL_MANAGEMENT_AND_CATERING_TECHNOLOGY = "hotel_management_and_catering_technology"
    COMPUTER_APPLICATIONS = "computer_applications"
    MANAGEMENT = "management"
    OTHER = "other"