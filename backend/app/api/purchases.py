from decimal import Decimal, ROUND_HALF_UP
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.dependencies import get_current_user
from app.api.permissions import require_permission

from app.models.user import User
from app.models.membership import OrganizationMember
from app.models.branch import Branch
from app.models.supplier import Supplier
from app.models.product import Product
from app.models.stock import Stock
from app.models.stock_movement import StockMovement
from app.models.purchase import Purchase, PurchaseItem

from app.schemas.purchase import (
    PurchaseCreateRequest,
    PurchasePaymentRequest,
    PurchaseResponse,
)

router = APIRouter(
    prefix="/purchases",
    tags=["Purchases"],
)


def calculate_payment_status(paid: Decimal, total: Decimal) -> str:
    if paid == 0:
        return "unpaid"
    if paid >= total:
        return "paid"
    return "partial"


# --------------------------------------------------
# CREATE PURCHASE
# --------------------------------------------------

@router.post(
    "/",
    response_model=PurchaseResponse,
    status_code=201,
)
def create_purchase(
    data: PurchaseCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    membership: OrganizationMember = Depends(
        require_permission("purchases.create")
    ),
):
    organization_id = membership.organization_id

    quantities = {}

    for item in data.items:
        quantities[item.product_id] = (
            quantities.get(item.product_id, Decimal("0"))
            + item.quantity
        )

    try:
        branch = db.scalar(
            select(Branch).where(
                Branch.id == data.branch_id,
                Branch.organization_id == organization_id,
                Branch.is_active.is_(True),
            )
        )

        supplier = db.scalar(
            select(Supplier).where(
                Supplier.id == data.supplier_id,
                Supplier.organization_id == organization_id,
                Supplier.is_active.is_(True),
            )
        )

        if not branch:
            raise HTTPException(
                status_code=404,
                detail="Active branch not found",
            )

        if not supplier:
            raise HTTPException(
                status_code=404,
                detail="Active supplier not found",
            )

        products = db.scalars(
            select(Product).where(
                Product.id.in_(list(quantities.keys())),
                Product.organization_id == organization_id,
                Product.is_active.is_(True),
            )
        ).all()

        if len(products) != len(quantities):
            raise HTTPException(
                status_code=404,
                detail="One or more products were not found or are inactive",
            )

        product_ids = {
            product.id for product in products
        }

        total_amount = Decimal("0")
        purchase_lines = []

        for product_id in sorted(product_ids):
            quantity = quantities[product_id]

            unit_cost = sum(
                (
                    item.unit_cost * item.quantity
                    for item in data.items
                    if item.product_id == product_id
                ),
                Decimal("0"),
            ) / quantity

            line_total = (
                quantity * unit_cost
            ).quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP,
            )

            total_amount += line_total

            purchase_lines.append({
                "product_id": product_id,
                "quantity": quantity,
                "unit_cost": unit_cost,
                "line_total": line_total,
            })

        total_amount = total_amount.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

        purchase = Purchase(
            organization_id=organization_id,
            branch_id=data.branch_id,
            supplier_id=data.supplier_id,
            reference=f"PUR-{uuid.uuid4().hex[:12].upper()}",
            total_amount=total_amount,
            paid_amount=Decimal("0"),
            payment_status="unpaid",
            status="draft",
            notes=data.notes,
            created_by=current_user.id,
        )

        db.add(purchase)
        db.flush()

        for line in purchase_lines:
            db.add(
                PurchaseItem(
                    purchase_id=purchase.id,
                    product_id=line["product_id"],
                    quantity=line["quantity"],
                    unit_cost=line["unit_cost"],
                    line_total=line["line_total"],
                )
            )

        db.commit()
        db.refresh(purchase)

        return purchase

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# RECEIVE PURCHASE
# --------------------------------------------------

@router.post(
    "/{purchase_id}/receive",
    response_model=PurchaseResponse,
)
def receive_purchase(
    purchase_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    membership: OrganizationMember = Depends(
        require_permission("purchases.edit")
    ),
):
    try:
        purchase = db.scalar(
            select(Purchase)
            .where(
                Purchase.id == purchase_id,
                Purchase.organization_id == membership.organization_id,
            )
            .with_for_update()
        )

        if not purchase:
            raise HTTPException(
                status_code=404,
                detail="Purchase not found",
            )

        if purchase.status != "draft":
            raise HTTPException(
                status_code=400,
                detail="This purchase has already been received or processed",
            )

        branch = db.scalar(
            select(Branch).where(
                Branch.id == purchase.branch_id,
                Branch.organization_id == membership.organization_id,
                Branch.is_active.is_(True),
            )
        )

        if not branch:
            raise HTTPException(
                status_code=400,
                detail="The purchase branch is unavailable or inactive",
            )

        items = db.scalars(
            select(PurchaseItem)
            .where(PurchaseItem.purchase_id == purchase.id)
            .order_by(PurchaseItem.product_id)
        ).all()

        if not items:
            raise HTTPException(
                status_code=400,
                detail="This purchase has no products",
            )

        for item in items:
            product = db.scalar(
                select(Product).where(
                    Product.id == item.product_id,
                    Product.organization_id == membership.organization_id,
                    Product.is_active.is_(True),
                )
            )

            if not product:
                raise HTTPException(
                    status_code=400,
                    detail=f"Product {item.product_id} is unavailable",
                )

            stock = db.scalar(
                select(Stock)
                .where(
                    Stock.organization_id == membership.organization_id,
                    Stock.branch_id == purchase.branch_id,
                    Stock.product_id == item.product_id,
                )
                .with_for_update()
            )

            if stock:
                stock.quantity = (
                    Decimal(str(stock.quantity))
                    + Decimal(str(item.quantity))
                )
            else:
                stock = Stock(
                    organization_id=membership.organization_id,
                    branch_id=purchase.branch_id,
                    product_id=item.product_id,
                    quantity=item.quantity,
                    reorder_level=Decimal("0"),
                )
                db.add(stock)

            db.add(
                StockMovement(
                    organization_id=membership.organization_id,
                    branch_id=purchase.branch_id,
                    product_id=item.product_id,
                    movement_type="purchase",
                    quantity=item.quantity,
                    reference=purchase.reference,
                    notes="Stock received from purchase",
                    created_by=current_user.id,
                )
            )

        purchase.status = "received"

        db.commit()
        db.refresh(purchase)

        return purchase

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# UPDATE PURCHASE PAYMENT
# --------------------------------------------------

@router.patch(
    "/{purchase_id}/payment",
    response_model=PurchaseResponse,
)
def update_purchase_payment(
    purchase_id: str,
    data: PurchasePaymentRequest,
    db: Session = Depends(get_db),
    membership: OrganizationMember = Depends(
        require_permission("purchases.edit")
    ),
):
    try:
        purchase = db.scalar(
            select(Purchase)
            .where(
                Purchase.id == purchase_id,
                Purchase.organization_id == membership.organization_id,
            )
            .with_for_update()
        )

        if not purchase:
            raise HTTPException(
                status_code=404,
                detail="Purchase not found",
            )

        if data.paid_amount > purchase.total_amount:
            raise HTTPException(
                status_code=400,
                detail="Paid amount cannot exceed purchase total",
            )

        purchase.paid_amount = data.paid_amount

        purchase.payment_status = calculate_payment_status(
            data.paid_amount,
            purchase.total_amount,
        )

        db.commit()
        db.refresh(purchase)

        return purchase

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# VIEW PURCHASE HISTORY
# --------------------------------------------------

@router.get(
    "/",
    response_model=list[PurchaseResponse],
)
def get_purchases(
    db: Session = Depends(get_db),
    membership: OrganizationMember = Depends(
        require_permission("purchases.view")
    ),
):
    query = (
        select(Purchase)
        .where(
            Purchase.organization_id == membership.organization_id
        )
        .order_by(Purchase.created_at.desc())
    )

    return db.scalars(query).all()


# --------------------------------------------------
# VIEW PURCHASE DETAILS
# --------------------------------------------------

@router.get(
    "/{purchase_id}",
    response_model=PurchaseResponse,
)
def get_purchase(
    purchase_id: str,
    db: Session = Depends(get_db),
    membership: OrganizationMember = Depends(
        require_permission("purchases.view")
    ),
):
    purchase = db.scalar(
        select(Purchase).where(
            Purchase.id == purchase_id,
            Purchase.organization_id == membership.organization_id,
        )
    )

    if not purchase:
        raise HTTPException(
            status_code=404,
            detail="Purchase not found",
        )

    return purchase