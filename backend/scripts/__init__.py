"""Loads FAKE sample data so you can try the portal before the real handbook is entered.

Run from the backend folder:   python -m scripts.seed_test_data

IMPORTANT: Everything here is invented placeholder text. Nothing is a real AICTE rule or
fee, and nothing is marked verified. Real data must come from the official handbook.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import Base, SessionLocal, engine
import app.models  # noqa: F401  (registers tables)
from app.models import HandbookSource
from app.schemas.fee import FeeRuleCreate
from app.schemas.handbook import HandbookCreate
from app.schemas.requirement import RequirementCreate
from app.services import fee_service, handbook_service, requirement_service

EDITION_NAME = "TEST ONLY Sample Edition"
PLACEHOLDER = "Sample text for testing. Replace with a real requirement from the official handbook."

# (category, title, applicability)
REQUIREMENTS = [
    ("classrooms", "TEST ONLY: Classroom requirement", {}),
    ("laboratories", "TEST ONLY: Laboratory requirement (undergraduate and postgraduate)",
     {"course_levels": ["undergraduate", "postgraduate"]}),
    ("laboratories", "TEST ONLY: Workshop requirement (diploma only)", {"course_levels": ["diploma"]}),
    ("library", "TEST ONLY: Library requirement", {}),
    ("faculty", "TEST ONLY: Faculty requirement", {}),
    ("equipment", "TEST ONLY: Equipment requirement (private institutions)",
     {"institution_types": ["private_self_financing"]}),
    ("documentation", "TEST ONLY: Institution documents", {}),
    ("documentation", "TEST ONLY: Documents for a new course", {"categories": ["new_course"]}),
    ("eligibility", "TEST ONLY: Eligibility condition", {}),
]

# (name, calculation_type, amount_inr)
FEE_RULES = [
    ("TEST ONLY: Flat processing fee", "fixed", 1000),
    ("TEST ONLY: Per-seat fee", "per_intake_seat", 10),
]


def seed(db: Session) -> dict:
    """Adds the sample data. Safe to run twice: does nothing if the edition already exists."""
    existing = db.scalars(select(HandbookSource).where(HandbookSource.edition_name == EDITION_NAME)).first()
    if existing is not None:
        return {"created": False, "handbook_id": existing.id}

    handbook = handbook_service.create_handbook(
        db, HandbookCreate(edition_name=EDITION_NAME, is_official=False)
    )
    for category, title, applicability in REQUIREMENTS:
        requirement_service.create_requirement(
            db,
            RequirementCreate(
                handbook_source_id=handbook.id, category=category, title=title,
                explanation=PLACEHOLDER, applicability=applicability,
            ),
        )
    for name, calculation_type, amount in FEE_RULES:
        fee_service.create_fee_rule(
            db,
            FeeRuleCreate(
                handbook_source_id=handbook.id, name=name,
                calculation_type=calculation_type, amount_inr=amount,
            ),
        )
    return {"created": True, "handbook_id": handbook.id,
            "requirements": len(REQUIREMENTS), "fee_rules": len(FEE_RULES)}


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        result = seed(db)
    if result["created"]:
        print(f"Created '{EDITION_NAME}' (id {result['handbook_id']}) with "
              f"{result['requirements']} requirements and {result['fee_rules']} fee rules.")
    else:
        print(f"'{EDITION_NAME}' already exists (id {result['handbook_id']}). Nothing changed.")


if __name__ == "__main__":
    main()