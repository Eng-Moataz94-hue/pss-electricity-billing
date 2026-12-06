import uuid

from app.exceptions.api import ConflictError, ForbiddenError, NotFoundError
from app.models.rbac import Permission, Role
from app.policies.rbac import AuthContext
from app.repositories.rbac_repository import RbacRepository


class RbacService:
    def __init__(self, db):
        self.repo = RbacRepository(db)

    def list_roles(self, context: AuthContext) -> list[dict]:
        return [
            {
                "role_id": role.role_id,
                "role_code": role.role_code,
                "role_name": role.role_name,
                "description": role.description,
                "permission_codes": self.repo.permission_codes_for_role(role.role_id),
            }
            for role in self.repo.list_roles()
        ]

    def list_permissions(self, module: str | None = None) -> list[Permission]:
        return list(self.repo.list_permissions(module))

    def resolve_roles(self, codes: list[str]) -> list[Role]:
        roles = [self.repo.get_role_by_code(code) for code in dict.fromkeys(codes)]
        return roles

    def resolve_permissions(self, codes: list[str]) -> list[Permission]:
        by_code = {permission.permission_code: permission for permission in self.repo.list_permissions()}
        result = []
        for code in dict.fromkeys(codes):
            permission = by_code.get(code)
            if permission is None:
                raise NotFoundError()
            result.append(permission)
        return result

    def guard_no_escalation(self, permission_codes: list[str], context: AuthContext) -> None:
        if context.is_super_admin:
            return
        allowed = set(context.permissions)
        if not set(permission_codes).issubset(allowed):
            raise ForbiddenError()

    def set_role_permissions(
        self, role_id: uuid.UUID, permission_codes: list[str], context: AuthContext
    ) -> None:
        self.guard_no_escalation(permission_codes, context)
        permissions = self.resolve_permissions(permission_codes)
        self.repo.replace_role_permissions(role_id, [permission.permission_id for permission in permissions])
        self.repo.save()

    def guard_role_assignment(self, role_codes: list[str], context: AuthContext) -> list[uuid.UUID]:
        roles = self.resolve_roles(role_codes)
        granted = self.repo.permission_codes_for_role_ids([role.role_id for role in roles])
        self.guard_no_escalation(granted, context)
        return [role.role_id for role in roles]

    def ensure_not_protected(self, user, context: AuthContext) -> None:
        if user.user_id == context.user.user_id:
            raise ConflictError()
        if user.is_super_admin and not context.is_super_admin:
            raise ForbiddenError()
