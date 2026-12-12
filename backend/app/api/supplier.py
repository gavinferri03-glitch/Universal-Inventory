import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.permissions import require_permission
from app.models.supplier import Supplier
from app.models.membership import OrganizationMember
from app.schemas.supplier import (
    SupplierCreateRequest,
    SupplierUpdateRequest,
    SupplierResponse,
)

router = APIRouter(
    prefix="/suppliers",
    tags=["Suppliers"],
)


@router.get("/", response_model=list[SupplierResponse])
def list_suppliers(
    membership: OrganizationMember = Depends(
        require_permission("suppliers.view")
    ),
    db: Session = Depends(get_db),
):
    return db.scalars(
        select(Supplier)
        .where(
            Supplier.organization_id == membership.organization_id
        )
        .order_by(Supplier.name)
    ).all()


@router.post(
    "/",
    response_model=SupplierResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_supplier(
    data: SupplierCreateRequest,
    membership: OrganizationMember = Depends(
        require_permission("suppliers.create")
    ),
    db: Session = Depends(get_db),
):
    requested_code = (data.code or "").strip()
    payment_terms = data.payment_terms.strip() or "Cash"

    supplier = Supplier(
        organization_id=membership.organization_id,
        name=data.name.strip(),
        code=requested_code or f"SUP-{uuid.uuid4().hex[:8].upper()}",
        contact_person=data.contact_person,
        phone=data.phone,
        email=str(data.email).lower() if data.email else None,
        address=data.address,
        tax_number=data.tax_number,
        payment_terms=payment_terms,
        notes=data.notes,
    )

    db.add(supplier)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A supplier with this name or code already exists",
        )

    db.refresh(supplier)
    return supplier


@router.patch("/{supplier_id}", response_model=SupplierResponse)
def update_supplier(
    supplier_id: str,
    data: SupplierUpdateRequest,
    membership: OrganizationMember = Depends(
        require_permission("suppliers.edit")
    ),
    db: Session = Depends(get_db),
):
    supplier = db.scalar(
        select(Supplier).where(
            Supplier.id == supplier_id,
            Supplier.organization_id == membership.organization_id,
        )
    )

    if not supplier:
        raise HTTPException(
            status_code=404,
            detail="Supplier not found",
        )

    updates = data.model_dump(exclude_unset=True)

    if updates.get("name") is not None:
        updates["name"] = updates["name"].strip()

    if updates.get("code") is not None:
        updates["code"] = updates["code"].strip()
        if not updates["code"]:
            raise HTTPException(
                status_code=400,
                detail="Supplier code cannot be empty",
            )

    if updates.get("email") is not None:
        updates["email"] = str(updates["email"]).lower()

    if updates.get("payment_terms") is not None:
        updates["payment_terms"] = (
            updates["payment_terms"].strip() or "Cash"
        )

    for field, value in updates.items():
        setattr(supplier, field, value)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A supplier with this name or code already exists",
        )

    db.refresh(supplier)
    return supplier
