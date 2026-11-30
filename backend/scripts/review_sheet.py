"""Creates a review sheet so a person can check each loaded entry against the handbook.

Run from the backend folder:
    python -m scripts.review_sheet data/handbook_data/fees_2024_27.json \
        --pdf data/handbooks/AICTE_handbook.pdf

It writes data/review/fees_review.md plus one picture per cited page (sideways pages are turned
upright). Open the .md file, compare each entry with its page picture, then run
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
from app.models import FeeRule, HandbookSource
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

    data = json.loads(Path(args.data_file).read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    page_index = PageIndex(args.pdf)

    lines = [
        "# Fee review sheet", "",
        "Compare every entry below with the handbook page. Mark an entry verified ONLY if the amount, the row,",
        "the column and the page all match what the book says. Entries with a note need your judgement.", "",
    ]
    pictures: dict[str, str | None] = {}
    with SessionLocal() as db:
        handbook = db.scalars(select(HandbookSource).where(HandbookSource.edition_name == data["handbook_edition"])).first()
        if handbook is None:
            raise SystemExit("Handbook edition not found. Run the ingestion and load scripts first.")
        for entry in data["fee_rules"]:
            rule = db.scalars(select(FeeRule).where(FeeRule.handbook_source_id == handbook.id, FeeRule.name == entry["name"])).first()
            if rule is None:
                raise SystemExit(f"Not loaded yet: {entry['name']}. Run scripts.load_handbook_data first.")
            label = str(rule.page_number)
            if label not in pictures:
                pictures[label] = render_page(args.pdf, page_index, label)
            conditions = describe_conditions(ApplicabilityConditions(**(rule.applicability or {})))
            lines += [
                f"## Fee rule #{rule.id}: {rule.name}", "",
                f"- **Status now:** {'VERIFIED' if rule.verified else 'unverified'}",
                f"- **Amount stored:** Rs. {rule.amount_paise / 100:,.2f}  ({rule.amount_paise / 10000000:.2f} lakh)",
                f"- **Applies when:** {'; '.join(conditions)}",
                f"- **Handbook reference:** {rule.section_ref}, printed page {rule.page_number} (PDF page {page_index.pdf_page(label)})",
                f"- **Page picture:** `data/review/{pictures[label]}`",
                f"- **Where to look:** {entry['where_to_look']}",
                f"- **Please confirm:** {entry['interpretation_note']}", "",
            ]
    sheet = OUT / "fees_review.md"
    sheet.write_text("\n".join(lines), encoding="utf-8")
    print(f"Review sheet written to {sheet}")
    print("Page pictures:", ", ".join(f"data/review/{p}" for p in pictures.values() if p))
    print("After checking, verify the correct ones, for example:")
    print("   python -m scripts.mark_verified fee-rules 1 2 3")


if __name__ == "__main__":
    main()