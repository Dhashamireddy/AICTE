"""Marking entries as verified. This is a deliberate, human-only step.

There is intentionally NO web endpoint for this: anyone who can reach the API must not be able
to declare data verified. It is done from the command line by the person who checked the book.
"""
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import FeeRule, Requirement
from app.services.exceptions import ConflictError, NotFoundError

KINDS = {"fee-rules": FeeRule, "requirements": Requirement}


def get_items(db: Session, kind: str, ids: list[int]) -> list:
    model = KINDS.get(kind)
    if model is None:
        raise ValueError(f"Unknown kind '{kind}'. Use one of: {', '.join(KINDS)}")
    items = list(db.scalars(select(model).where(model.id.in_(ids)).order_by(model.id)))
    missing = sorted(set(ids) - {item.id for item in items})
    if missing:
        raise NotFoundError(f"{kind} with id {', '.join(map(str, missing))}")
    return items


def mark_verified(db: Session, kind: str, ids: list[int]) -> list:
    items = get_items(db, kind, ids)
    for item in items:
        if not item.section_ref or not item.page_number:
            raise ConflictError(f"#{item.id} has no handbook reference, so it cannot be verified")
    for item in items:
        item.verified = True
        item.verified_on = date.today()
    db.commit()
    return items