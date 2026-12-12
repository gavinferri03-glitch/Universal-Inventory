from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.permissions import require_permission

from app.models.membership import OrganizationMember
from app.models.product import Product
from app.models.sales import Sale
from app.models.stock import Stock


router = APIRouter(
    prefix="/reports",
    tags=["Reports"],
)


@router.get("/sales-summary")
def get_sales_summary(
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    branch_id: str | None = None,
    db: Session = Depends(get_db),
    membership: OrganizationMember = Depends(
        require_permission("reports.view")
    ),
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="Start date must be before or equal to end date",
        )

    filters = [Sale.organization_id == membership.organization_id]

    if start_date:
        filters.append(Sale.created_at >= start_date)

    if end_date:
        filters.append(Sale.created_at <= end_date)

    if branch_id:
        filters.append(Sale.branch_id == branch_id)

    result = db.execute(
        select(
            func.count(Sale.id).label("sales_count"),
            func.coalesce(func.sum(Sale.subtotal), 0).label("subtotal"),
            func.coalesce(func.sum(Sale.discount_amount), 0).label("discounts"),
            func.coalesce(func.sum(Sale.tax_amount), 0).label("tax"),
            func.coalesce(func.sum(Sale.total_amount), 0).label("total"),
            func.coalesce(func.sum(Sale.paid_amount), 0).label("paid"),
        ).where(*filters)
    ).one()

    return {
        "sales_count": result.sales_count,
        "subtotal": result.subtotal,
        "discounts": result.discounts,
        "tax": result.tax,
        "total": result.total,
        "paid": result.paid,
        "outstanding": result.total - result.paid,
    }


@router.get("/low-stock")
def get_low_stock_report(
    branch_id: str | None = None,
    db: Session = Depends(get_db),
    membership: OrganizationMember = Depends(
        require_permission("reports.view")
    ),
):
    filters = [
        Stock.organization_id == membership.organization_id,
        Product.organization_id == membership.organization_id,
        Product.is_active.is_(True),
        Stock.quantity <= Stock.reorder_level,
    ]

    if branch_id:
        filters.append(Stock.branch_id == branch_id)

    query = (
        select(
            Product.id.label("product_id"),
            Product.name.label("product_name"),
            Product.code.label("product_code"),
            Stock.branch_id,
            Stock.quantity,
            Stock.reorder_level,
        )
        .join(Stock, Stock.product_id == Product.id)
        .where(*filters)
        .order_by(Product.name)
    )

    return [
        dict(row)
        for row in db.execute(query).mappings().all()
    ]


@router.get("/stock-valuation")
def get_stock_valuation_report(
    branch_id: str | None = None,
    db: Session = Depends(get_db),
    membership: OrganizationMember = Depends(
        require_permission("reports.view")
    ),
):
    filters = [
        Stock.organization_id == membership.organization_id,
        Product.organization_id == membership.organization_id,
        Product.is_active.is_(True),
    ]

    if branch_id:
        filters.append(Stock.branch_id == branch_id)

    stock_value = Stock.quantity * Product.purchase_price

    query = (
        select(
            Product.id.label("product_id"),
            Product.name.label("product_name"),
            Product.code.label("product_code"),
            Stock.branch_id,
            Stock.quantity,
            Product.purchase_price,
            stock_value.label("stock_value"),
        )
        .join(Stock, Stock.product_id == Product.id)
        .where(*filters)
        .order_by(Product.name)
    )

    rows = [
        dict(row)
        for row in db.execute(query).mappings().all()
    ]

    total_value = sum(
        (row["stock_value"] for row in rows),
        start=0,
    )

    return {
        "items": rows,
        "total_value": total_value,
    }