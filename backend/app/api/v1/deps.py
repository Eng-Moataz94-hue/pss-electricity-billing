from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.auth_service import AuthService
from app.services.rbac_service import RbacService
from app.services.user_service import UserService


def get_auth_service() -> AuthService:
    return AuthService()


def get_rbac_service(db: Session = Depends(get_db)) -> RbacService:
    return RbacService(db)


def get_user_service(
    db: Session = Depends(get_db),
    auth_service: AuthService = Depends(get_auth_service),
) -> UserService:
    return UserService(db, auth_service)
