"""Loads fee data from a JSON file into the database, checking every entry against the PDF.

Run from the backend folder:
    python -m scripts.load_handbook_data data/handbook_data/fees_2024_27.json \
        --pdf data/handbooks/AICTE_handbook.pdf

Everything loads as UNVERIFIED. Use scripts.review_sheet and scripts.mark_verified afterwards.
Add --check-only to run the PDF checks without saving anything.
"""
import argparse
import json
from pathlib import Path

import app.models  # noqa: F401  (registers tables)
from app.database import Base, SessionLocal, engine
from app.ingestion.page_index import PageIndex
from app.services.seed_loader import DataError, load_fee_rules


def main() -> None:
    parser = argparse.ArgumentParser(description="Load handbook data from JSON.")
    parser.add_argument("data_file")
    parser.add_argument("--pdf", required=True, help="The handbook PDF the data is checked against")
    parser.add_argument("--check-only", action="store_true", help="Check against the PDF but save nothing")
    args = parser.parse_args()

    for path in (args.data_file, args.pdf):
        if not Path(path).is_file():
            raise SystemExit(f"File not found: {path}")

    data = json.loads(Path(args.data_file).read_text(encoding="utf-8"))
    print("Reading the PDF to check every entry against it...")
    page_index = PageIndex(args.pdf)

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        try:
            if args.check_only:
                from app.services.seed_loader import _check_evidence
                problems: list[str] = []
                for entry in data["fee_rules"]:
                    _check_evidence(entry, page_index, problems)
                if problems:
                    raise DataError(problems)
                print(f"OK: all {len(data['fee_rules'])} entries are backed by their cited pages. Nothing saved.")
                return
            result = load_fee_rules(db, data["handbook_edition"], data["fee_rules"], page_index)
        except DataError as error:
            print("\nNOTHING WAS SAVED. These problems must be fixed first:")
            for problem in error.problems:
                print(f"  - {problem}")
            raise SystemExit(1)

    print(f"Fee rules: {result['created']} created, {result['updated']} updated, {result['unchanged']} unchanged.")
    print("All are UNVERIFIED. Next: python -m scripts.review_sheet", args.data_file, "--pdf", args.pdf)


if __name__ == "__main__":
    main()