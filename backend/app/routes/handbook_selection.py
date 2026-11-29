from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.application import ApplicationRead
from app.schemas.handbook_selection import HandbookSelection
from app.services import handbook_selection_service

router = APIRouter(tags=["Applications"])


@router.put("/applications/{application_id}/handbook", response_model=ApplicationRead)
def select_handbook(application_id: int, payload: HandbookSelection, db: Session = Depends(get_db)):
    return handbook_selection_service.select_handbook(db, application_id, payload.handbook_source_id)