"""Reads an official handbook PDF into the database.

Example (run from the backend folder):
    python -m scripts.ingest_handbook data/handbooks/AICTE_handbook.pdf \
        --name "Approval Process Handbook 2024-25 to 2026-27" --year "2024-25 to 2026-27"

Add --official ONLY if you downloaded the PDF from the official AICTE website.
"""
import argparse
from datetime import date
from pathlib import Path

from sqlalchemy import select

import app.models  # noqa: F401  (registers tables)
from app.database import Base, SessionLocal, engine
from app.ingestion.pipeline import ingest_handbook
from app.models import HandbookSource


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest a handbook PDF.")
    parser.add_argument("pdf", help="Path to the PDF file")
    parser.add_argument("--name", required=True, help="Edition name, as printed on the cover")
    parser.add_argument("--year", help="Academic year(s) covered, e.g. '2024-25 to 2026-27'")
    parser.add_argument("--url", help="Where the PDF was downloaded from")
    parser.add_argument("--official", action="store_true", help="Mark as downloaded from the official AICTE site")
    args = parser.parse_args()

    pdf = Path(args.pdf)
    if not pdf.is_file():
        raise SystemExit(f"File not found: {pdf}")

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        handbook = db.scalars(select(HandbookSource).where(HandbookSource.edition_name == args.name)).first()
        if handbook is None:
            handbook = HandbookSource(
                edition_name=args.name, academic_year=args.year, file_name=pdf.name, source_url=args.url,
                is_official=args.official, verified_on=date.today() if args.official else None,
            )
            db.add(handbook)
            db.commit()
            db.refresh(handbook)
            print(f"Created handbook edition #{handbook.id}: {handbook.edition_name}")
        else:
            print(f"Using existing handbook edition #{handbook.id}: {handbook.edition_name}")

        print("Reading the PDF (table detection makes this take a couple of minutes)...")
        stats = ingest_handbook(db, str(pdf), handbook.id)

    print(f"PDF pages:            {stats['pdf_pages']}")
    print(f"Pages with a number:  {stats['pages_with_label']}")
    print(f"Chunks stored:        {stats['chunks']}")
    print(f"Chunks near tables:   {stats['chunks_with_table']}  (flagged: numbers must be checked on the page)")
    print(f"Unreliable pages:     {stats['unreliable_pages']}  (printed sideways, flagged)")


if __name__ == "__main__":
    main()