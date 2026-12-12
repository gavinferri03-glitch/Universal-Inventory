from fastapi import Depends, HTTPException, status

from app.api.dependencies import get_current_membership
from app.models.membership import OrganizationMember


ROLE_PERMISSIONS = {
    "owner": {"*"},
    "admin": {
        "products.*",
        "categories.*",
        "suppliers.*",
        "branches.*",
        "stock.*",
        "sales.*",
        "purchases.*",
        "reports.*",
        "users.view",
        "users.create",
        "users.edit",
    },
    "manager": {
        "products.view",
        "products.create",
        "products.edit",
        "categories.view",
        "suppliers.view",
        "branches.view",
        "stock.*",
        "sales.*",
        "purchases.*",
        "reports.view",
    },
    "staff": set(),
}


def has_permission(
    membership: OrganizationMember,
    permission: str
) -> bool:

    role = membership.role.lower()

    if role == "owner":
        return True

    custom_permissions = membership.permissions or {}

    # Explicit permission settings override role defaults.
    if permission in custom_permissions:
        return custom_permissions[permission] is True

    role_permissions = ROLE_PERMISSIONS.get(role, set())

    if "*" in role_permissions:
        return True

    module = permission.split(".", 1)[0]

    return (
        permission in role_permissions
        or f"{module}.*" in role_permissions
    )


def require_permission(permission: str):

    def permission_checker(
        membership: OrganizationMember = Depends(
            get_current_membership
        )
    ):

        if not has_permission(membership, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: {permission}"
            )

        return membership

    return permission_checker