# Importing every model here makes sure SQLAlchemy knows about all tables.
from app.models.application import Application
from app.models.checklist_item import ChecklistItem
from app.models.handbook_source import HandbookSource
from app.models.institution import Institution
from app.models.requirement import Requirement
from app.models.user import User

__all__ = ["Application", "ChecklistItem", "HandbookSource", "Institution", "Requirement", "User"]