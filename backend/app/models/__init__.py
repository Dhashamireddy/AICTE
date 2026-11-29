# Importing every model here makes sure SQLAlchemy knows about all tables.
from app.models.application import Application
from app.models.checklist_item import ChecklistItem
from app.models.fee_estimate import FeeEstimate
from app.models.fee_rule import FeeRule
from app.models.handbook_chunk import HandbookChunk
from app.models.handbook_source import HandbookSource
from app.models.institution import Institution
from app.models.requirement import Requirement
from app.models.user import User

__all__ = [
    "Application", "ChecklistItem", "FeeEstimate", "FeeRule", "HandbookChunk",
    "HandbookSource", "Institution", "Requirement", "User",
]