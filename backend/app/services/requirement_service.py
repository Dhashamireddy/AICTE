from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Application, HandbookSource, Requirement
from app.models.enums import InstitutionAttribute, InstitutionType
from app.schemas.requirement import RequirementCreate
from app.services.application_service import get_application
from app.services.exceptions import ConflictError, NotFoundError


def create_requirement(db: Session, payload: RequirementCreate) -> Requirement:
    if db.get(HandbookSource, payload.handbook_source_id) is None:
        raise NotFoundError("Handbook edition")
    data = payload.model_dump(mode="json")  # enums become plain strings for the database
    # model_dump(mode="json") turns the date into text; convert it back to a date object.
    data["verified_on"] = payload.verified_on
    requirement = Requirement(**data)
    db.add(requirement)
    db.commit()
    db.refresh(requirement)
    return requirement


def list_requirements(db: Session, handbook_source_id: int | None = None, category: str | None = None):
    stmt = select(Requirement).order_by(Requirement.id)
    if handbook_source_id is not None:
        stmt = stmt.where(Requirement.handbook_source_id == handbook_source_id)
    if category is not None:
        stmt = stmt.where(Requirement.category == category)
    return list(db.scalars(stmt))


# ---------------- the requirements engine ----------------

def conditions_match(conditions: dict | None, application: Application) -> bool:
    """Checks applicability conditions against an application.

    For each condition list: empty means "applies to all"; otherwise the application's
    value must be in the list. All three conditions must pass.
    Used by BOTH requirements and fee rules.
    """
    conditions = conditions or {}
    checks = [
        (conditions.get("institution_types"), application.institution.institution_type),
        (conditions.get("course_levels"), application.course_level),
        (conditions.get("categories"), application.category),
    ]
    return all(not allowed or actual in allowed for allowed, actual in checks)

def institution_attributes(institution) -> set[str]:
    """The attributes of an institution that conditions can test (see InstitutionAttribute)."""
    attributes = set()
    if institution.institution_type == InstitutionType.GOVERNMENT.value:
        attributes.add(InstitutionAttribute.GOVERNMENT.value)
    if institution.institution_type == InstitutionType.CENTRAL_OR_STATE_UNIVERSITY.value:
        attributes.add(InstitutionAttribute.CENTRAL_OR_STATE_UNIVERSITY.value)
    if institution.in_special_region:
        attributes.add(InstitutionAttribute.SPECIAL_REGION.value)
    if institution.exclusively_for_women:
        attributes.add(InstitutionAttribute.WOMEN_ONLY.value)
    if institution.exclusively_for_pwbd:
        attributes.add(InstitutionAttribute.PWBD_ONLY.value)
    return attributes


def conditions_match(conditions: dict | None, application: Application) -> bool:
    """Checks applicability conditions against an application. All conditions must pass.

    Empty/missing conditions mean "no restriction". Used by BOTH requirements and fee rules.
    """
    conditions = conditions or {}
    institution = application.institution

    lists = [
        (conditions.get("institution_types"), institution.institution_type),
        (conditions.get("course_levels"), application.course_level),
        (conditions.get("categories"), application.category),
    ]
    if not all(not allowed or actual in allowed for allowed, actual in lists):
        return False

    required = conditions.get("existing_approval")
    if required is not None and institution.has_existing_aicte_approval != required:
        return False

    attributes = institution_attributes(institution)
    any_of = conditions.get("any_of_attributes") or []
    if any_of and not attributes.intersection(any_of):
        return False
    none_of = conditions.get("none_of_attributes") or []
    if none_of and attributes.intersection(none_of):
        return False
    return True


def requirement_applies(requirement: Requirement, application: Application) -> bool:
    """Decides if ONE requirement applies to ONE application."""
    return conditions_match(requirement.applicability, application)


def get_applicable_requirements(db: Session, application_id: int) -> list[Requirement]:
    """All requirements from the application's handbook edition that apply to it.

    Only the application's own edition is searched, so outdated and current
    regulations are never mixed.
    """
    application = get_application(db, application_id)
    if application.handbook_source_id is None:
        raise ConflictError("Select a handbook edition for this application first")
    candidates = list_requirements(db, handbook_source_id=application.handbook_source_id)
    return [r for r in candidates if requirement_applies(r, application)]