from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.enums import RequirementCategory
from app.schemas.requirement import RequirementCreate, RequirementRead
from app.services import requirement_service

router = APIRouter(prefix="/requirements", tags=["Requirements"])


@router.post("", response_model=RequirementRead, status_code=status.HTTP_201_CREATED)
def create_requirement(payload: RequirementCreate, db: Session = Depends(get_db)):
    return requirement_service.create_requirement(db, payload)


@router.get("", response_model=list[RequirementRead])
def list_requirements(
    handbook_source_id: int | None = Query(None, gt=0),
    category: RequirementCategory | None = None,
    db: Session = Depends(get_db),
):
    return requirement_service.list_requirements(
        db, handbook_source_id, category.value if category else None
    )