from pydantic import BaseModel, Field, EmailStr
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.dependencies import get_current_membership
from app.api.permissions import require_permission
from app.models.membership import OrganizationMember
from app.models.user import User


router = APIRouter(prefix="/members", tags=["Business Members"])


class AddMemberRequest(BaseModel):
    email: EmailStr
    role: str = Field(default="staff")


class UpdateMemberRequest(BaseModel):
    role: str | None = None
    permissions: dict[str, bool] | None = None


def check_role_assignment(actor_role: str, new_role: str):
    actor_role = actor_role.lower()
    new_role = new_role.lower()

    allowed_roles = ["admin", "manager", "staff"]

    if new_role not in allowed_roles:
        raise HTTPException(
            status_code=403,
            detail="This role cannot be assigned through member management"
        )

    if actor_role not in ["owner", "admin"]:
        raise HTTPException(
            status_code=403,
            detail="You cannot assign member roles"
        )

    if actor_role == "admin" and new_role == "admin":
        raise HTTPException(
            status_code=403,
            detail="Admins cannot appoint other admins"
        )


@router.get("/")
def list_members(
    membership: OrganizationMember = Depends(
        require_permission("users.view")
    ),
    db: Session = Depends(get_db),
):
    results = db.execute(
        select(OrganizationMember, User.email)
        .join(User, User.id == OrganizationMember.user_id)
        .where(
            OrganizationMember.organization_id
            == membership.organization_id
        )
        .order_by(OrganizationMember.created_at)
    ).all()

    return {
        "members": [
            {
                "id": member.id,
                "user_id": member.user_id,
                "email": email,
                "role": member.role,
                "permissions": member.permissions or {},
                "created_at": member.created_at,
            }
            for member, email in results
        ],
        "total": len(results),
    }


@router.post("/", status_code=status.HTTP_201_CREATED)
def add_member(
    data: AddMemberRequest,
    membership: OrganizationMember = Depends(
        require_permission("users.create")
    ),
    db: Session = Depends(get_db),
):
    email = str(data.email).strip().lower()

    user = db.scalar(
        select(User).where(User.email == email)
    )

    if not user or not user.is_active:
        raise HTTPException(
            status_code=404,
            detail="No active registered user found with this email"
        )

    existing = db.scalar(
        select(OrganizationMember).where(
            OrganizationMember.organization_id
            == membership.organization_id,
            OrganizationMember.user_id == user.id,
        )
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail="This user is already a member of the business"
        )

    role = data.role.lower()
    check_role_assignment(membership.role, role)

    new_membership = OrganizationMember(
        organization_id=membership.organization_id,
        user_id=user.id,
        role=role,
        permissions={},
    )

    db.add(new_membership)
    db.commit()
    db.refresh(new_membership)

    return {
        "message": "Member added successfully",
        "member_id": new_membership.id,
        "email": user.email,
        "role": new_membership.role,
    }


@router.patch("/{member_id}")
def update_member(
    member_id: str,
    data: UpdateMemberRequest,
    membership: OrganizationMember = Depends(
        require_permission("users.edit")
    ),
    db: Session = Depends(get_db),
):
    target = db.scalar(
        select(OrganizationMember).where(
            OrganizationMember.id == member_id,
            OrganizationMember.organization_id
            == membership.organization_id,
        )
    )

    if not target:
        raise HTTPException(
            status_code=404,
            detail="Business member not found"
        )

    if target.id == membership.id:
        raise HTTPException(
            status_code=400,
            detail="You cannot modify your own membership here"
        )

    if target.role == "owner":
        raise HTTPException(
            status_code=403,
            detail="Owner membership cannot be modified here"
        )

    if data.role is not None:
        new_role = data.role.lower()
        check_role_assignment(membership.role, new_role)
        target.role = new_role

    if data.permissions is not None:
        if membership.role != "owner":
            raise HTTPException(
                status_code=403,
                detail="Only the owner can change custom permissions"
            )

        target.permissions = data.permissions

    db.commit()
    db.refresh(target)

    return {
        "message": "Member updated successfully",
        "member_id": target.id,
        "role": target.role,
        "permissions": target.permissions or {},
    }


@router.delete("/{member_id}")
def remove_member(
    member_id: str,
    membership: OrganizationMember = Depends(
        require_permission("users.edit")
    ),
    db: Session = Depends(get_db),
):
    target = db.scalar(
        select(OrganizationMember).where(
            OrganizationMember.id == member_id,
            OrganizationMember.organization_id
            == membership.organization_id,
        )
    )

    if not target:
        raise HTTPException(
            status_code=404,
            detail="Business member not found"
        )

    if target.id == membership.id:
        raise HTTPException(
            status_code=400,
            detail="You cannot remove yourself"
        )

    if target.role == "owner":
        raise HTTPException(
            status_code=403,
            detail="Owner membership cannot be removed"
        )

    db.delete(target)
    db.commit()

    return {"message": "Member removed successfully"}