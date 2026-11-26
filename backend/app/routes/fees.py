from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.fee import FeeEstimateRead, FeeRuleCreate, FeeRuleRead
from app.services import fee_service

router = APIRouter(tags=["Fees"])


@router.post("/fee-rules", response_model=FeeRuleRead, status_code=status.HTTP_201_CREATED)
def create_fee_rule(payload: FeeRuleCreate, db: Session = Depends(get_db)):
    return fee_service.create_fee_rule(db, payload)


@router.get("/fee-rules", response_model=list[FeeRuleRead])
def list_fee_rules(handbook_source_id: int | None = Query(None, gt=0), db: Session = Depends(get_db)):
    return fee_service.list_fee_rules(db, handbook_source_id)


@router.post(
    "/applications/{application_id}/fees/estimate",
    response_model=FeeEstimateRead,
    status_code=status.HTTP_201_CREATED,
)
def calculate_fee_estimate(application_id: int, db: Session = Depends(get_db)):
    return fee_service.calculate_estimate(db, application_id)


@router.get("/applications/{application_id}/fees/estimate", response_model=FeeEstimateRead)
def latest_fee_estimate(application_id: int, db: Session = Depends(get_db)):
    return fee_service.get_latest_estimate(db, application_id)