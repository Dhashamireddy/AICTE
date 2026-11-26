from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Application, HandbookSource, Requirement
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