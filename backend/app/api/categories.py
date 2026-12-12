import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.permissions import require_permission
from app.models.category import Category
from app.models.membership import OrganizationMember
from app.schemas.category import (
    CategoryCreateRequest,
    CategoryUpdateRequest,
    CategoryResponse,
)

router = APIRouter(
    prefix="/categories",
    tags=["Categories"],
)


@router.get("/", response_model=list[CategoryResponse])
def list_categories(
    membership: OrganizationMember = Depends(
        require_permission("categories.view")
    ),
    db: Session = Depends(get_db),
):
    return db.scalars(
        select(Category)
        .where(
            Category.organization_id == membership.organization_id
        )
        .order_by(Category.name)
    ).all()


@router.post(
    "/",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_category(
    data: CategoryCreateRequest,
    membership: OrganizationMember = Depends(
        require_permission("categories.create")
    ),
    db: Session = Depends(get_db),
):
    category = Category(
        organization_id=membership.organization_id,
        name=data.name.strip(),
        code=f"CAT-{uuid.uuid4().hex[:8].upper()}",
        description=data.description,
    )

    db.add(category)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A category with this name already exists",
        )

    db.refresh(category)
    return category


@router.patch("/{category_id}", response_model=CategoryResponse)
def update_category(
    category_id: str,
    data: CategoryUpdateRequest,
    membership: OrganizationMember = Depends(
        require_permission("categories.edit")
    ),
    db: Session = Depends(get_db),
):
    category = db.scalar(
        select(Category).where(
            Category.id == category_id,
            Category.organization_id == membership.organization_id,
        )
    )

    if not category:
        raise HTTPException(
            status_code=404,
            detail="Category not found",
        )

    updates = data.model_dump(exclude_unset=True)

    if "name" in updates and updates["name"] is not None:
        updates["name"] = updates["name"].strip()

    for field, value in updates.items():
        setattr(category, field, value)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A category with this name already exists",
        )

    db.refresh(category)
    return category