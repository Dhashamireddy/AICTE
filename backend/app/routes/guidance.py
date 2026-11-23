"""Endpoints that give an application its personalised guidance."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.checklist import ChecklistItemRead, ChecklistItemUpdate, ChecklistRead
from app.schemas.requirement import RequirementRead
from app.services import checklist_service, requirement_service

router = APIRouter(tags=["Guidance"])


@router.get("/applications/{application_id}/requirements", response_model=list[RequirementRead])
def applicable_requirements(application_id: int, db: Session = Depends(get_db)):
    return requirement_service.get_applicable_requirements(db, application_id)


@router.post("/applications/{application_id}/checklist/generate", response_model=ChecklistRead)
def generate_checklist(application_id: int, db: Session = Depends(get_db)):
    return checklist_service.generate_checklist(db, application_id)


@router.get("/applications/{application_id}/checklist", response_model=ChecklistRead)
def get_checklist(
    application_id: int,
    item_type: str | None = Query(None, pattern="^(infrastructure|document)$"),
    db: Session = Depends(get_db),
):
    return checklist_service.list_checklist(db, application_id, item_type)


@router.patch("/checklist/{item_id}", response_model=ChecklistItemRead)
def update_checklist_item(item_id: int, payload: ChecklistItemUpdate, db: Session = Depends(get_db)):
    return checklist_service.update_item(db, item_id, payload)