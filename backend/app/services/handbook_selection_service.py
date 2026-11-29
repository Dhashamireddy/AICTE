from sqlalchemy.orm import Session

from app.models import Application, HandbookSource
from app.services.application_service import get_application
from app.services.exceptions import ConflictError, NotFoundError


def select_handbook(db: Session, application_id: int, handbook_source_id: int) -> Application:
    """Sets the handbook edition of an application that has none yet.

    Once chosen, the edition cannot be changed. Checklists and fee estimates are built
    from one edition's rules, and switching later would silently mix old and new rules.
    """
    application = get_application(db, application_id)
    if db.get(HandbookSource, handbook_source_id) is None:
        raise NotFoundError("Handbook edition")
    if application.handbook_source_id is not None and application.handbook_source_id != handbook_source_id:
        raise ConflictError(
            "This application already uses a handbook edition. "
            "Create a new application to use a different edition."
        )
    application.handbook_source_id = handbook_source_id
    db.commit()
    return get_application(db, application_id)