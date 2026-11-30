"""Marks entries as VERIFIED after YOU have checked them against the handbook.

Run from the backend folder, for example:
    python -m scripts.mark_verified fee-rules 1 2 3

It shows each entry and asks you to type YES. This is deliberately a manual, command-line-only
step: nothing in the web app can declare data verified.
"""
import argparse

import app.models  # noqa: F401
from app.database import SessionLocal
from app.services import verification_service
from app.services.exceptions import ConflictError, NotFoundError


def main() -> None:
    parser = argparse.ArgumentParser(description="Mark entries as verified.")
    parser.add_argument("kind", choices=list(verification_service.KINDS))
    parser.add_argument("ids", nargs="+", type=int)
    args = parser.parse_args()

    with SessionLocal() as db:
        try:
            items = verification_service.get_items(db, args.kind, args.ids)
        except NotFoundError as error:
            raise SystemExit(f"Not found: {error}")

        print("You are about to mark these as VERIFIED against the official handbook:\n")
        for item in items:
            title = getattr(item, "name", None) or getattr(item, "title", "")
            print(f"  #{item.id}  {title}")
            print(f"        source: {item.section_ref}, printed page {item.page_number}")
        answer = input("\nHave you checked each one against the handbook page? Type YES to confirm: ")
        if answer.strip() != "YES":
            raise SystemExit("Cancelled. Nothing was changed.")
        try:
            verification_service.mark_verified(db, args.kind, args.ids)
        except ConflictError as error:
            raise SystemExit(str(error))
    print(f"Marked {len(items)} {args.kind} as verified.")


if __name__ == "__main__":
    main()