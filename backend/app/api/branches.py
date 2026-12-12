import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.permissions import require_permission
from app.models.branch import Branch
from app.models.membership import OrganizationMember
from app.schemas.branch import (
    BranchCreateRequest,
    BranchUpdateRequest,
    BranchResponse,
)

router = APIRouter(
    prefix="/branches",
    tags=["Branches"],
)


@router.get("/", response_model=list[BranchResponse])
def list_branches(
    membership: OrganizationMember = Depends(
        require_permission("branches.view")
    ),
    db: Session = Depends(get_db),
):
    return db.scalars(
        select(Branch)
        .where(
            Branch.organization_id == membership.organization_id
        )
        .order_by(Branch.is_main.desc(), Branch.name)
    ).all()


@router.post(
    "/",
    response_model=BranchResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_branch(
    data: BranchCreateRequest,
    membership: OrganizationMember = Depends(
        require_permission("branches.create")
    ),
    db: Session = Depends(get_db),
):
    existing_branches = db.scalars(
        select(Branch).where(
            Branch.organization_id == membership.organization_id
        )
    ).all()

    is_main = data.is_main or not existing_branches

    if is_main:
        for existing_branch in existing_branches:
            existing_branch.is_main = False

    branch = Branch(
        organization_id=membership.organization_id,
        name=data.name.strip(),
        code=f"BR-{uuid.uuid4().hex[:8].upper()}",
        city=data.city.strip() if data.city else None,
        address=data.address.strip() if data.address else None,
        phone=data.phone.strip() if data.phone else None,
        email=data.email.strip().lower() if data.email else None,
        manager_name=(
            data.manager_name.strip() if data.manager_name else None
        ),
        is_main=is_main,
    )

    db.add(branch)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A branch with this name already exists",
        )

    db.refresh(branch)
    return branch


@router.patch("/{branch_id}", response_model=BranchResponse)
def update_branch(
    branch_id: str,
    data: BranchUpdateRequest,
    membership: OrganizationMember = Depends(
        require_permission("branches.edit")
    ),
    db: Session = Depends(get_db),
):
    branch = db.scalar(
        select(Branch).where(
            Branch.id == branch_id,
            Branch.organization_id == membership.organization_id,
        )
    )

    if not branch:
        raise HTTPException(
            status_code=404,
            detail="Branch not found",
        )

    updates = data.model_dump(exclude_unset=True)

    if updates.get("name") is not None:
        updates["name"] = updates["name"].strip()

    if updates.get("city") is not None:
        updates["city"] = updates["city"].strip() or None

    if updates.get("address") is not None:
        updates["address"] = updates["address"].strip() or None

    if updates.get("phone") is not None:
        updates["phone"] = updates["phone"].strip() or None

    if updates.get("email") is not None:
        updates["email"] = updates["email"].strip().lower() or None

    if updates.get("manager_name") is not None:
        updates["manager_name"] = (
            updates["manager_name"].strip() or None
        )

    if updates.get("is_main") is True:
        other_branches = db.scalars(
            select(Branch).where(
                Branch.organization_id == membership.organization_id,
                Branch.id != branch.id,
            )
        ).all()

        for other_branch in other_branches:
            other_branch.is_main = False

    if updates.get("is_active") is False and branch.is_active:
        active_branches = db.scalars(
            select(Branch).where(
                Branch.organization_id == membership.organization_id,
                Branch.is_active.is_(True),
                Branch.id != branch.id,
            )
        ).all()

        if not active_branches:
            raise HTTPException(
                status_code=400,
                detail="At least one active branch must remain",
            )

        if branch.is_main:
            active_branches[0].is_main = True
            branch.is_main = False

    for field, value in updates.items():
        setattr(branch, field, value)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A branch with this name already exists",
        )

    db.refresh(branch)
    return branch
