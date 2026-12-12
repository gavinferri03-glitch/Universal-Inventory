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
from app.models.product import Product
from app.models.stock import Stock
from app.models.stock_movement import StockMovement
from app.models.sales import Sale, SaleItem

from app.schemas.sale import SaleCreateRequest, SaleResponse


router = APIRouter(
    prefix="/sales",
    tags=["Sales"],
)


def calculate_payment_status(paid: Decimal, total: Decimal) -> str:
    if paid == 0:
        return "unpaid"
    if paid >= total:
        return "paid"
    return "partial"


@router.post(
    "/",
    response_model=SaleResponse,
    status_code=201,
)
def create_sale(
    data: SaleCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    membership: OrganizationMember = Depends(
        require_permission("sales.create")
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

        if not branch:
            raise HTTPException(
                status_code=404,
                detail="Active branch not found",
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

        products_by_id = {product.id: product for product in products}

        sale_lines = []
        subtotal = Decimal("0")

        for product_id in sorted(quantities):
            quantity = quantities[product_id]
            unit_price = Decimal(
                str(products_by_id[product_id].selling_price)
            )
            line_total = (quantity * unit_price).quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP,
            )
            subtotal += line_total

            sale_lines.append({
                "product_id": product_id,
                "quantity": quantity,
                "unit_price": unit_price,
                "line_total": line_total,
            })

        subtotal = subtotal.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )
        discount_amount = data.discount_amount.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

        if discount_amount > subtotal:
            raise HTTPException(
                status_code=400,
                detail="Discount cannot exceed the sale subtotal",
            )

        # Tax is zero until business tax settings are connected.
        tax_amount = Decimal("0.00")
        total_amount = subtotal + tax_amount - discount_amount

        if data.paid_amount > total_amount:
            raise HTTPException(
                status_code=400,
                detail="Paid amount cannot exceed sale total",
            )

        stocks = {}
        for product_id in sorted(quantities):
            stock = db.scalar(
                select(Stock)
                .where(
                    Stock.organization_id == organization_id,
                    Stock.branch_id == data.branch_id,
                    Stock.product_id == product_id,
                )
                .with_for_update()
            )

            available = (
                Decimal(str(stock.quantity))
                if stock
                else Decimal("0")
            )

            if available < quantities[product_id]:
                product_name = products_by_id[product_id].name
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Insufficient stock for {product_name}. "
                        f"Available: {available}, "
                        f"requested: {quantities[product_id]}"
                    ),
                )

            stocks[product_id] = stock

        sale = Sale(
            organization_id=organization_id,
            branch_id=data.branch_id,
            reference=f"SALE-{uuid.uuid4().hex[:12].upper()}",
            subtotal=subtotal,
            tax_amount=tax_amount,
            discount_amount=discount_amount,
            total_amount=total_amount,
            paid_amount=data.paid_amount,
            payment_status=calculate_payment_status(
                data.paid_amount,
                total_amount,
            ),
            status="completed",
            notes=data.notes,
            created_by=current_user.id,
        )

        db.add(sale)
        db.flush()

        for line in sale_lines:
            db.add(
                SaleItem(
                    sale_id=sale.id,
                    product_id=line["product_id"],
                    quantity=line["quantity"],
                    unit_price=line["unit_price"],
                    line_total=line["line_total"],
                )
            )

            stock = stocks[line["product_id"]]
            stock.quantity = (
                Decimal(str(stock.quantity)) - line["quantity"]
            )

            db.add(
                StockMovement(
                    organization_id=organization_id,
                    branch_id=data.branch_id,
                    product_id=line["product_id"],
                    movement_type="sale",
                    quantity=line["quantity"],
                    reference=sale.reference,
                    notes="Stock deducted from sale",
                    created_by=current_user.id,
                )
            )

        db.commit()
        db.refresh(sale)
        return sale

    except Exception:
        db.rollback()
        raise


@router.get(
    "/",
    response_model=list[SaleResponse],
)
def get_sales(
    db: Session = Depends(get_db),
    membership: OrganizationMember = Depends(
        require_permission("sales.view")
    ),
):
    query = (
        select(Sale)
        .where(Sale.organization_id == membership.organization_id)
        .order_by(Sale.created_at.desc())
    )
    return db.scalars(query).all()


@router.get(
    "/{sale_id}",
    response_model=SaleResponse,
)
def get_sale(
    sale_id: str,
    db: Session = Depends(get_db),
    membership: OrganizationMember = Depends(
        require_permission("sales.view")
    ),
):
    sale = db.scalar(
        select(Sale).where(
            Sale.id == sale_id,
            Sale.organization_id == membership.organization_id,
        )
    )

    if not sale:
        raise HTTPException(
            status_code=404,
            detail="Sale not found",
        )

    return sale