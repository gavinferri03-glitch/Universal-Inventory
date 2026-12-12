
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.dependencies import get_current_user
from app.core.tokens import create_access_token
from app.models.user import User
from app.models.organization import Organization
from app.models.membership import OrganizationMember
from app.schemas.business import (
    BusinessCreateRequest,
    BusinessResponse,
    BusinessListResponse,
    BusinessSwitchRequest,
)


router = APIRouter(prefix="/businesses", tags=["Businesses"])


@router.get("/", response_model=BusinessListResponse)
def list_businesses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    results = db.execute(
        select(Organization, OrganizationMember.role)
        .join(
            OrganizationMember,
            OrganizationMember.organization_id == Organization.id
        )
        .where(OrganizationMember.user_id == current_user.id)
        .order_by(Organization.created_at)
    ).all()

    businesses = [
        BusinessResponse(
            id=organization.id,
            name=organization.name,
            slug=organization.slug,
            role=role,
            created_at=organization.created_at,
        )
        for organization, role in results
    ]

    return BusinessListResponse(
        businesses=businesses,
        total=len(businesses),
    )


@router.post(
    "/",
    response_model=BusinessResponse,
    status_code=status.HTTP_201_CREATED
)
def create_business(
    data: BusinessCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    organization = Organization(
        name=data.name.strip(),
        slug=f"org-{uuid.uuid4().hex[:12]}"
    )

    db.add(organization)
    db.flush()

    membership = OrganizationMember(
        organization_id=organization.id,
        user_id=current_user.id,
        role="owner"
    )

    db.add(membership)
    db.commit()
    db.refresh(organization)

    return BusinessResponse(
        id=organization.id,
        name=organization.name,
        slug=organization.slug,
        role="owner",
        created_at=organization.created_at,
    )


@router.post("/switch")
def switch_business(
    data: BusinessSwitchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    membership = db.scalar(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == data.organization_id,
            OrganizationMember.user_id == current_user.id
        )
    )

    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not belong to this business"
        )

    token = create_access_token(
        user_id=current_user.id,
        organization_id=data.organization_id
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "user_id": current_user.id,
        "organization_id": data.organization_id,
        "role": membership.role,
    }
