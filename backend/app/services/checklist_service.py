from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import ChecklistItem
from app.models.enums import ApplicationStatus, ChecklistStatus, checklist_type
from app.schemas.checklist import ChecklistItemUpdate
from app.services.application_service import get_application
from app.services.exceptions import NotFoundError
from app.services.requirement_service import get_applicable_requirements


def _summary(items: list[ChecklistItem]) -> dict:
    total = len(items)
    counts = {s.value: 0 for s in ChecklistStatus}
    for item in items:
        counts[item.status] += 1
    percent = round(counts["done"] / total * 100, 1) if total else 0.0
    return {
        "total": total,
        "pending": counts["pending"],
        "in_progress": counts["in_progress"],
        "done": counts["done"],
        "percent_complete": percent,
    }


def list_checklist(db: Session, application_id: int, item_type: str | None = None) -> dict:
    get_application(db, application_id)  # raises 404 if the application does not exist
    stmt = (
        select(ChecklistItem)
        .options(joinedload(ChecklistItem.requirement))
        .where(ChecklistItem.application_id == application_id)
        .order_by(ChecklistItem.id)
    )
    items = list(db.scalars(stmt))
    if item_type is not None:
        items = [i for i in items if i.item_type == item_type]
    return {"items": items, "summary": _summary(items)}


def generate_checklist(db: Session, application_id: int) -> dict:
    """Creates checklist items for every applicable infrastructure/document requirement.

    Safe to call repeatedly: items that already exist are skipped, so progress is kept.
    """
    application = get_application(db, application_id)
    applicable = get_applicable_requirements(db, application_id)

    existing = set(
        db.scalars(select(ChecklistItem.requirement_id).where(ChecklistItem.application_id == application_id))
    )
    try:
        for requirement in applicable:
            if checklist_type(requirement.category) is None:
                continue  # eligibility requirements are not tickable items
            if requirement.id in existing:
                continue
            db.add(ChecklistItem(application_id=application_id, requirement_id=requirement.id))
        if application.status == ApplicationStatus.DRAFT.value:
            application.status = ApplicationStatus.IN_PROGRESS.value
        db.commit()
    except Exception:
        db.rollback()
        raise
    return list_checklist(db, application_id)


def update_item(db: Session, item_id: int, payload: ChecklistItemUpdate) -> ChecklistItem:
    item = db.scalars(
        select(ChecklistItem).options(joinedload(ChecklistItem.requirement)).where(ChecklistItem.id == item_id)
    ).first()
    if item is None:
        raise NotFoundError("Checklist item")
    if payload.status is not None:
        item.status = payload.status.value
    if payload.notes is not None:
        item.notes = payload.notes
    db.commit()
    db.refresh(item)
    return item