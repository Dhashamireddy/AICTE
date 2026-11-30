from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import FeeEstimate, FeeRule, HandbookSource
from app.models.enums import FeeCalculationType
from app.schemas.fee import FeeRuleCreate
from app.services.application_service import get_application
from app.services.exceptions import ConflictError, NotFoundError
from app.services.requirement_service import conditions_match


def create_fee_rule(db: Session, payload: FeeRuleCreate) -> FeeRule:
    if db.get(HandbookSource, payload.handbook_source_id) is None:
        raise NotFoundError("Handbook edition")
    rule = FeeRule(
        handbook_source_id=payload.handbook_source_id,
        name=payload.name,
        description=payload.description,
        calculation_type=payload.calculation_type.value,
        # Decimal -> whole paise. 1500.50 rupees becomes 150050 paise.
        amount_paise=int((payload.amount_inr * 100).to_integral_value()),
        applicability=payload.applicability.model_dump(mode="json"),
        section_ref=payload.section_ref,
        page_number=payload.page_number,
        verified=payload.verified,
        verified_on=payload.verified_on,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


def list_fee_rules(db: Session, handbook_source_id: int | None = None) -> list[FeeRule]:
    stmt = select(FeeRule).order_by(FeeRule.id)
    if handbook_source_id is not None:
        stmt = stmt.where(FeeRule.handbook_source_id == handbook_source_id)
    return list(db.scalars(stmt))


def _paise_to_inr(paise: int) -> float:
    return float(Decimal(paise) / 100)


def calculate_estimate(db: Session, application_id: int) -> FeeEstimate:
    """Calculates fees for an application and saves the result.

    Only fee rules from the application's own handbook edition are used.
    """
    application = get_application(db, application_id)
    if application.handbook_source_id is None:
        raise ConflictError("Select a handbook edition for this application first")

    handbook = db.get(HandbookSource, application.handbook_source_id)
    rules = [
        r for r in list_fee_rules(db, application.handbook_source_id)
        if conditions_match(r.applicability, application)
    ]

    breakdown: list[dict] = []
    total_paise = 0
    for rule in rules:
        if rule.calculation_type == FeeCalculationType.PER_INTAKE_SEAT.value:
            quantity = application.proposed_intake
        else:
            quantity = 1
        line_paise = rule.amount_paise * quantity
        total_paise += line_paise
        breakdown.append({
            "rule_id": rule.id,
            "name": rule.name,
            "calculation_type": rule.calculation_type,
            "unit_amount_inr": _paise_to_inr(rule.amount_paise),
            "quantity": quantity,
            "line_total_inr": _paise_to_inr(line_paise),
            "verified": rule.verified,
            "section_ref": rule.section_ref,
            "page_number": rule.page_number,
        })

    unverified_count = sum(1 for line in breakdown if not line["verified"])
    assumptions = [f"Calculated using handbook edition: {handbook.edition_name}."]
    if any(line["calculation_type"] == FeeCalculationType.PER_INTAKE_SEAT.value for line in breakdown):
        assumptions.append(f"Per-seat fees use the proposed intake of {application.proposed_intake}.")
    if not breakdown:
        assumptions.append(
            "No fee rules are stored for this handbook edition and application, so the total is 0 "
            "and is NOT a real estimate."
        )
    if unverified_count:
        for rule in rules:
            if rule.description:
                assumptions.append(f"Note on '{rule.name}': {rule.description}")
        assumptions.append(
            f"{unverified_count} fee line(s) use UNVERIFIED amounts. "
            "Check them against the official handbook before relying on them."
        )
        
    assumptions.append(
        "Only fee rules stored in this system are included, so the list may be incomplete. "
        "This is an academic prototype estimate, not an official AICTE fee statement."
    )

    estimate = FeeEstimate(
        application_id=application_id,
        handbook_source_id=application.handbook_source_id,
        total_paise=total_paise,
        breakdown=breakdown,
        assumptions=assumptions,
        has_unverified_fees=unverified_count > 0,
    )
    db.add(estimate)
    db.commit()
    db.refresh(estimate)
    return estimate


def get_latest_estimate(db: Session, application_id: int) -> FeeEstimate:
    get_application(db, application_id)  # 404 if the application does not exist
    estimate = db.scalars(
        select(FeeEstimate)
        .where(FeeEstimate.application_id == application_id)
        .order_by(FeeEstimate.id.desc())
    ).first()
    if estimate is None:
        raise NotFoundError("Fee estimate")
    return estimate