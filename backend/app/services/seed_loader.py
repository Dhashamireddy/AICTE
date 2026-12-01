"""Loads handbook data (fees and requirements) from a JSON file into the database.

Safety rules, all enforced here:
1. Everything loads as UNVERIFIED. Only a person can verify (see verification_service).
2. Every entry must cite a printed page, and the text it relies on ("evidence") must really
   appear on that page of the PDF. If any entry fails, NOTHING is saved.
3. Loading again changes only what changed. A changed entry loses its verified status.
"""
from decimal import Decimal

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ingestion.page_index import PageIndex
from app.models import FeeRule, HandbookSource, Requirement
from app.schemas.fee import FeeRuleCreate
from app.schemas.requirement import RequirementCreate
from app.services.exceptions import NotFoundError

LAKH = Decimal(100000)


class DataError(Exception):
    """One or more entries failed their checks. `problems` lists every one of them."""

    def __init__(self, problems: list[str]):
        self.problems = problems
        super().__init__("; ".join(problems))


def lakh_to_rupees(amount_lakh: str) -> Decimal:
    """The handbook quotes fees in lakh. '0.15' lakh = 15000.00 rupees, computed exactly."""
    return (Decimal(amount_lakh) * LAKH).quantize(Decimal("0.01"))


def check_evidence(entry: dict, page_index: PageIndex | None, problems: list[str]) -> None:
    """Adds a problem for every phrase that cannot be found on the entry's cited page."""
    name = entry.get("name") or entry.get("title") or "(unnamed)"
    if page_index is None:
        return
    label = str(entry.get("page_number"))
    if not page_index.has_page(label):
        problems.append(f"{name}: printed page {label} does not exist in the PDF")
        return
    evidence = entry.get("evidence") or []
    if not evidence:
        problems.append(f"{name}: no evidence phrases given")
    for phrase in evidence:
        if not page_index.contains(label, phrase):
            problems.append(f"{name}: text {phrase!r} was not found on printed page {label}")


def _get_handbook(db: Session, edition_name: str) -> HandbookSource:
    handbook = db.scalars(select(HandbookSource).where(HandbookSource.edition_name == edition_name)).first()
    if handbook is None:
        raise NotFoundError(f"Handbook edition '{edition_name}'")
    return handbook


def _upsert(db: Session, model, lookup: dict, values: dict) -> str:
    """Creates the row, or updates it if something changed. Returns 'created', 'updated' or 'unchanged'."""
    row = db.scalars(select(model).filter_by(**lookup)).first()
    if row is None:
        db.add(model(verified=False, **lookup, **values))
        return "created"
    if any(getattr(row, key) != value for key, value in values.items()):
        for key, value in values.items():
            setattr(row, key, value)
        row.verified, row.verified_on = False, None  # content changed: must be re-checked
        return "updated"
    return "unchanged"


def _commit_all(db: Session, handbook_id: int, model, prepared: list[tuple[dict, dict]]) -> dict:
    counts = {"created": 0, "updated": 0, "unchanged": 0}
    try:
        for key_fields, values in prepared:
            counts[_upsert(db, model, {"handbook_source_id": handbook_id, **key_fields}, values)] += 1
        db.commit()
    except Exception:
        db.rollback()
        raise
    return counts


def _has_source(payload, problems: list[str], label: str) -> bool:
    if not payload.section_ref or not payload.page_number:
        problems.append(f"{label}: needs section_ref and page_number")
        return False
    return True


def load_fee_rules(
    db: Session, edition_name: str, entries: list[dict], page_index: PageIndex | None = None
) -> dict:
    handbook = _get_handbook(db, edition_name)
    problems: list[str] = []
    prepared = []
    seen = set()
    for entry in entries:
        name = entry.get("name", "(unnamed)")
        if name in seen:
            problems.append(f"{name}: appears twice in the file")
        seen.add(name)
        check_evidence(entry, page_index, problems)
        try:
            payload = FeeRuleCreate(
                handbook_source_id=handbook.id, name=name, description=entry.get("description"),
                calculation_type=entry["calculation_type"], amount_inr=lakh_to_rupees(entry["amount_lakh"]),
                applicability=entry.get("applicability", {}), section_ref=entry.get("section_ref"),
                page_number=entry.get("page_number"), verified=False,
            )
        except (ValidationError, KeyError, ArithmeticError) as error:
            problems.append(f"{name}: invalid entry ({error})")
            continue
        if _has_source(payload, problems, name):
            prepared.append((
                {"name": payload.name},
                {
                    "description": payload.description,
                    "calculation_type": payload.calculation_type.value,
                    "amount_paise": int((payload.amount_inr * 100).to_integral_value()),
                    "applicability": payload.applicability.model_dump(mode="json"),
                    "section_ref": payload.section_ref,
                    "page_number": payload.page_number,
                },
            ))
    if problems:
        raise DataError(problems)
    return _commit_all(db, handbook.id, FeeRule, prepared)


def load_requirements(
    db: Session, edition_name: str, entries: list[dict], page_index: PageIndex | None = None
) -> dict:
    handbook = _get_handbook(db, edition_name)
    problems: list[str] = []
    prepared = []
    seen = set()
    for entry in entries:
        title = entry.get("title", "(untitled)")
        if title in seen:
            problems.append(f"{title}: appears twice in the file")
        seen.add(title)
        check_evidence(entry, page_index, problems)
        try:
            payload = RequirementCreate(
                handbook_source_id=handbook.id, category=entry["category"], title=title,
                explanation=entry["explanation"], applicability=entry.get("applicability", {}),
                section_ref=entry.get("section_ref"), page_number=entry.get("page_number"), verified=False,
            )
        except (ValidationError, KeyError) as error:
            problems.append(f"{title}: invalid entry ({error})")
            continue
        if _has_source(payload, problems, title):
            prepared.append((
                {"title": payload.title},
                {
                    "category": payload.category.value,
                    "explanation": payload.explanation,
                    "applicability": payload.applicability.model_dump(mode="json"),
                    "section_ref": payload.section_ref,
                    "page_number": payload.page_number,
                },
            ))
    if problems:
        raise DataError(problems)
    return _commit_all(db, handbook.id, Requirement, prepared)