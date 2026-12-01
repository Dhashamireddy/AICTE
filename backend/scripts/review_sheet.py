"""Creates a review sheet so a person can check each loaded entry against the handbook.

Run from the backend folder:
    python -m scripts.review_sheet data/handbook_data/documents_2024_27.json \
        --pdf data/handbooks/AICTE_handbook.pdf

It writes data/review/<file name>_review.md plus one picture per cited page (sideways pages are
turned upright). Open the .md file, compare each entry with its page picture, then run
scripts.mark_verified for the ones that are correct.
"""
import argparse
import json
from pathlib import Path

import pymupdf
from sqlalchemy import select

import app.models  # noqa: F401
from app.database import SessionLocal
from app.ingestion.page_index import PageIndex
from app.models import FeeRule, HandbookSource, Requirement
from app.schemas.requirement import ApplicabilityConditions
from app.utils_text import describe_conditions

OUT = Path("data/review")


def render_page(pdf_path: str, page_index: PageIndex, label: str) -> str | None:
    pdf_page = page_index.pdf_page(label)
    if pdf_page is None:
        return None
    doc = pymupdf.open(pdf_path)
    page = doc[pdf_page - 1]
    if not page_index.is_reliable(label):
        page.set_rotation((page.rotation + 90) % 360)  # sideways page: turn it upright
    file_name = f"page-{label}.png"
    page.get_pixmap(dpi=110).save(OUT / file_name)
    return file_name


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a review sheet.")
    parser.add_argument("data_file")
    parser.add_argument("--pdf", required=True)
    args = parser.parse_args()

    data_path = Path(args.data_file)
    data = json.loads(data_path.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    page_index = PageIndex(args.pdf)

    lines = [
        f"# Review sheet: {data_path.stem}", "",
        "Compare every entry below with the handbook page. Mark an entry verified ONLY if the text, the",
        "conditions and the page all match what the book says. Entries with a note need your judgement.", "",
    ]
    kinds_to_verify: dict[str, list[int]] = {}
    pictures: dict[str, str | None] = {}
    with SessionLocal() as db:
        handbook = db.scalars(select(HandbookSource).where(HandbookSource.edition_name == data["handbook_edition"])).first()
        if handbook is None:
            raise SystemExit("Handbook edition not found. Run the ingestion and load scripts first.")

        def stored(model, field, value):
            row = db.scalars(select(model).where(model.handbook_source_id == handbook.id, getattr(model, field) == value)).first()
            if row is None:
                raise SystemExit(f"Not loaded yet: {value}. Run scripts.load_handbook_data first.")
            return row

        def common(row, entry):
            label = str(row.page_number)
            if label not in pictures:
                pictures[label] = render_page(args.pdf, page_index, label)
            conditions = describe_conditions(ApplicabilityConditions(**(row.applicability or {})))
            note = entry.get("interpretation_note")
            return [
                f"- **Status now:** {'VERIFIED' if row.verified else 'unverified'}",
                f"- **Applies when:** {'; '.join(conditions)}",
                f"- **Handbook reference:** {row.section_ref}, printed page {row.page_number} (PDF page {page_index.pdf_page(label)})",
                f"- **Page picture:** `data/review/{pictures[label]}`",
                f"- **Where to look:** {entry['where_to_look']}",
            ] + ([f"- **Please confirm:** {note}"] if note else []) + [""]

        for entry in data.get("fee_rules", []):
            rule = stored(FeeRule, "name", entry["name"])
            kinds_to_verify.setdefault("fee-rules", []).append(rule.id)
            lines += [f"## Fee rule #{rule.id}: {rule.name}", "",
                      f"- **Amount stored:** Rs. {rule.amount_paise / 100:,.2f}  ({rule.amount_paise / 10000000:.2f} lakh)"]
            lines += common(rule, entry)
        for entry in data.get("requirements", []):
            req = stored(Requirement, "title", entry["title"])
            kinds_to_verify.setdefault("requirements", []).append(req.id)
            lines += [f"## Requirement #{req.id}: {req.title}", "", f"- **What it says here:** {req.explanation}"]
            lines += common(req, entry)

    sheet = OUT / f"{data_path.stem}_review.md"
    sheet.write_text("\n".join(lines), encoding="utf-8")
    print(f"Review sheet written to {sheet}")
    print("Page pictures:", ", ".join(f"data/review/{p}" for p in pictures.values() if p))
    print("After checking, verify the correct ones, for example:")
    for kind, ids in kinds_to_verify.items():
        print(f"   python -m scripts.mark_verified {kind} {' '.join(map(str, ids[:6]))}{' ...' if len(ids) > 6 else ''}")


if __name__ == "__main__":
    main()