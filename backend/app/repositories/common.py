from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.exceptions.api import ConflictError


def commit_or_conflict(db: Session) -> None:
    """Commit the session, converting unique/constraint violations to a uniform 409."""
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError() from exc
