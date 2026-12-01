"""add programme_group to applications

Adds the "programme group" question (Engineering and Technology, Management, ...) that decides
which of the handbook's land, library and faculty norms apply (Annexures 3-5).

Revision ID: 0001
Revises:
"""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

# A frozen copy of the allowed values. Migrations must never import the live enum, because a
# migration has to keep meaning the same thing even if the enum changes years later.
PROGRAMME_GROUPS = (
    "engineering_and_technology", "planning", "applied_arts_and_crafts", "design",
    "hotel_management_and_catering_technology", "computer_applications", "management", "other",
)


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "applications" not in inspector.get_table_names():
        raise RuntimeError(
            "The database has no tables yet. Start the server (or run one of the scripts) once so the "
            "tables are created, then run this again."
        )
    if "programme_group" in {column["name"] for column in inspector.get_columns("applications")}:
        return  # a database created from the current models already has it
    allowed = ", ".join(f"'{group}'" for group in PROGRAMME_GROUPS)
    # A plain ADD COLUMN: SQLite adds it in place, so no table is rebuilt and no data is touched.
    op.execute(
        "ALTER TABLE applications ADD COLUMN programme_group VARCHAR(50) "
        f"CONSTRAINT ck_application_programme_group CHECK (programme_group IS NULL OR programme_group IN ({allowed}))"
    )


def downgrade() -> None:
    raise NotImplementedError(
        "SQLite cannot drop a column that has a constraint without rebuilding the table, which is risky "
        "with foreign keys. Restore from a backup instead."
    )