import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.permissions import has_permission, require_permission
from app.models.branch import Branch
from app.models.category import Category
from app.models.membership import OrganizationMember
from app.models.product import Product
from app.models.stock import Stock
from app.models.stock_movement import StockMovement
from app.models.supplier import Supplier
from app.schemas.product import (
    ProductCreateRequest,
    ProductUpdateRequest,
    ProductResponse,
)

router = APIRouter(
    prefix="/products",
    tags=["Products"],
)


def validate_category(
    category_id: str | None,
    organization_id: str,
    db: Session,
):
    if category_id is None:
        return

    category = db.scalar(
        select(Category).where(
            Category.id == category_id,
            Category.organization_id == organization_id,
            Category.is_active.is_(True),
        )
    )

    if not category:
        raise HTTPException(
            status_code=400,
            detail="Category not found or inactive in this business",
        )


def validate_supplier(
    supplier_id: str | None,
    organization_id: str,
    db: Session,
):
    if supplier_id is None:
        return

    supplier = db.scalar(
        select(Supplier).where(
            Supplier.id == supplier_id,
            Supplier.organization_id == organization_id,
            Supplier.is_active.is_(True),
        )
    )

    if not supplier:
        raise HTTPException(
            status_code=400,
            detail="Supplier not found or inactive in this business",
        )


@router.get("/", response_model=list[ProductResponse])
def list_products(
    membership: OrganizationMember = Depends(
        require_permission("products.view")
    ),
    db: Session = Depends(get_db),
):
    return db.scalars(
        select(Product)
        .where(Product.organization_id == membership.organization_id)
        .order_by(Product.name)
    ).all()


@router.post(
    "/",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_product(
    data: ProductCreateRequest,
    membership: OrganizationMember = Depends(
        require_permission("products.create")
    ),
    db: Session = Depends(get_db),
):
    validate_category(
        data.category_id,
        membership.organization_id,
        db,
    )
    validate_supplier(
        data.supplier_id,
        membership.organization_id,
        db,
    )

    branch_id = data.branch_id.strip() if data.branch_id else None
    branch = None

    if branch_id:
        branch = db.scalar(
            select(Branch).where(
                Branch.id == branch_id,
                Branch.organization_id == membership.organization_id,
                Branch.is_active.is_(True),
            )
        )
        if not branch:
            raise HTTPException(
                status_code=400,
                detail="Branch not found or inactive in this business",
            )

        if not has_permission(membership, "stock.edit"):
            raise HTTPException(
                status_code=403,
                detail="Permission denied: stock.edit",
            )

        if (
            data.opening_quantity > Decimal("0")
            and not has_permission(membership, "stock.adjust")
        ):
            raise HTTPException(
                status_code=403,
                detail="Permission denied: stock.adjust",
            )
    elif (
        data.opening_quantity > Decimal("0")
        or data.reorder_level > Decimal("0")
    ):
        raise HTTPException(
            status_code=400,
            detail="A branch is required to set opening stock or reorder level",
        )

    requested_code = (data.code or "").strip()
    product = Product(
        organization_id=membership.organization_id,
        category_id=data.category_id,
        supplier_id=data.supplier_id,
        name=data.name.strip(),
        code=requested_code or f"PRD-{uuid.uuid4().hex[:10].upper()}",
        barcode=data.barcode.strip() if data.barcode else None,
        description=data.description.strip() if data.description else None,
        unit=data.unit.strip() or "pcs",
        purchase_price=data.purchase_price,
        selling_price=data.selling_price,
    )

    db.add(product)

    try:
        db.flush()

        if branch is not None:
            stock = Stock(
                organization_id=membership.organization_id,
                branch_id=branch.id,
                product_id=product.id,
                quantity=data.opening_quantity,
                reorder_level=data.reorder_level,
            )
            db.add(stock)

            if data.opening_quantity > Decimal("0"):
                db.add(
                    StockMovement(
                        organization_id=membership.organization_id,
                        branch_id=branch.id,
                        product_id=product.id,
                        movement_type="opening",
                        quantity=data.opening_quantity,
                        reference=f"OPEN-{product.code}",
                        notes="Opening stock at product creation.",
                        created_by=membership.user_id,
                    )
                )

        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="This product code or barcode is already registered",
        )
    except Exception:
        db.rollback()
        raise

    db.refresh(product)
    return product


@router.patch("/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: str,
    data: ProductUpdateRequest,
    membership: OrganizationMember = Depends(
        require_permission("products.edit")
    ),
    db: Session = Depends(get_db),
):
    product = db.scalar(
        select(Product).where(
            Product.id == product_id,
            Product.organization_id == membership.organization_id,
        )
    )

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found",
        )

    updates = data.model_dump(exclude_unset=True)
    reorder_level = updates.pop("reorder_level", None)

    if reorder_level is not None:
        if not has_permission(membership, "stock.edit"):
            raise HTTPException(
                status_code=403,
                detail="Permission denied: stock.edit",
            )

        stocks = db.scalars(
            select(Stock).where(
                Stock.organization_id == membership.organization_id,
                Stock.product_id == product.id,
            )
        ).all()

        for stock in stocks:
            stock.reorder_level = reorder_level

    if "category_id" in updates:
        validate_category(
            updates["category_id"],
            membership.organization_id,
            db,
        )

    if "supplier_id" in updates:
        validate_supplier(
            updates["supplier_id"],
            membership.organization_id,
            db,
        )

    if updates.get("name") is not None:
        updates["name"] = updates["name"].strip()

    if updates.get("barcode") is not None:
        updates["barcode"] = updates["barcode"].strip() or None

    if updates.get("description") is not None:
        updates["description"] = updates["description"].strip() or None

    if updates.get("unit") is not None:
        updates["unit"] = updates["unit"].strip() or "pcs"

    for field, value in updates.items():
        setattr(product, field, value)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="This product code or barcode is already registered",
        )

    db.refresh(product)
    return product
