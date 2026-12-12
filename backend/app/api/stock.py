from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.dependencies import get_current_user
from app.api.permissions import require_permission
from app.models.user import User
from app.models.membership import OrganizationMember
from app.models.stock import Stock
from app.models.stock_movement import StockMovement
from app.models.branch import Branch
from app.models.product import Product

from app.schemas.stock_movement import (
    StockMovementCreateRequest,
    StockMovementResponse,
)
from app.schemas.stock import (
    StockResponse,
    LowStockResponse,
    StockUpdateRequest,
    StockInitializeRequest,
)

router = APIRouter(prefix="/stock", tags=["Stock"])

@router.post("/initialize", response_model=StockResponse)
def initialize_stock(
    data: StockInitializeRequest,
    db: Session = Depends(get_db),
    membership: OrganizationMember = Depends(
        require_permission("stock.edit")
    ),
):
    branch = db.scalar(
        select(Branch).where(
            Branch.id == data.branch_id,
            Branch.organization_id == membership.organization_id,
            Branch.is_active.is_(True),
        )
    )

    product = db.scalar(
        select(Product).where(
            Product.id == data.product_id,
            Product.organization_id == membership.organization_id,
            Product.is_active.is_(True),
        )
    )

    if not branch:
        raise HTTPException(
            status_code=404,
            detail="Active branch not found",
        )

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Active product not found",
        )

    stock = db.scalar(
        select(Stock)
        .where(
            Stock.organization_id == membership.organization_id,
            Stock.branch_id == data.branch_id,
            Stock.product_id == data.product_id,
        )
        .with_for_update()
    )

    if stock:
        stock.reorder_level = data.reorder_level
    else:
        stock = Stock(
            organization_id=membership.organization_id,
            branch_id=data.branch_id,
            product_id=data.product_id,
            quantity=Decimal("0"),
            reorder_level=data.reorder_level,
        )
        db.add(stock)

    db.commit()
    db.refresh(stock)
    return stock

@router.get("/", response_model=list[StockResponse])
def get_stock(
    branch_id: str | None = None,
    db: Session = Depends(get_db),
    membership: OrganizationMember = Depends(
        require_permission("stock.view")
    ),
):
    query = select(Stock).where(
        Stock.organization_id == membership.organization_id
    )

    if branch_id:
        query = query.where(Stock.branch_id == branch_id)

    return db.scalars(
        query.order_by(Stock.updated_at.desc())
    ).all()


@router.get("/low-stock", response_model=list[LowStockResponse])
def get_low_stock(
    branch_id: str | None = None,
    db: Session = Depends(get_db),
    membership: OrganizationMember = Depends(
        require_permission("stock.view")
    ),
):
    query = select(Stock).where(
        Stock.organization_id == membership.organization_id,
        Stock.quantity <= Stock.reorder_level,
    )

    if branch_id:
        query = query.where(Stock.branch_id == branch_id)

    stocks = db.scalars(query).all()

    return [
        LowStockResponse(
            product_id=item.product_id,
            branch_id=item.branch_id,
            quantity=item.quantity,
            reorder_level=item.reorder_level,
        )
        for item in stocks
    ]


@router.patch(
    "/{stock_id}/reorder-level",
    response_model=StockResponse,
)
def update_reorder_level(
    stock_id: str,
    data: StockUpdateRequest,
    db: Session = Depends(get_db),
    membership: OrganizationMember = Depends(
        require_permission("stock.edit")
    ),
):
    stock = db.scalar(
        select(Stock).where(
            Stock.id == stock_id,
            Stock.organization_id == membership.organization_id,
        )
    )

    if not stock:
        raise HTTPException(
            status_code=404,
            detail="Stock record not found",
        )

    stock.reorder_level = data.reorder_level

    db.commit()
    db.refresh(stock)

    return stock


@router.post(
    "/movements",
    response_model=StockMovementResponse,
    status_code=201,
)
def create_stock_movement(
    data: StockMovementCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    membership: OrganizationMember = Depends(
        require_permission("stock.adjust")
    ),
):
    movement_types = {
        "opening",
        "purchase",
        "sale",
        "sale_return",
        "purchase_return",
        "adjustment_in",
        "adjustment_out",
    }

    movement_type = data.movement_type.lower().strip()

    if movement_type not in movement_types:
        raise HTTPException(
            status_code=400,
            detail="Invalid stock movement type",
        )

    if movement_type in {
        "sale",
        "purchase_return",
        "adjustment_out",
    }:
        quantity_change = -data.quantity
    else:
        quantity_change = data.quantity

    try:
        branch = db.scalar(
            select(Branch).where(
                Branch.id == data.branch_id,
                Branch.organization_id == membership.organization_id,
                Branch.is_active.is_(True),
            )
        )

        product = db.scalar(
            select(Product).where(
                Product.id == data.product_id,
                Product.organization_id == membership.organization_id,
                Product.is_active.is_(True),
            )
        )

        if not branch:
            raise HTTPException(
                status_code=404,
                detail="Active branch not found",
            )

        if not product:
            raise HTTPException(
                status_code=404,
                detail="Active product not found",
            )

        stock = db.scalar(
            select(Stock)
            .where(
                Stock.organization_id == membership.organization_id,
                Stock.branch_id == data.branch_id,
                Stock.product_id == data.product_id,
            )
            .with_for_update()
        )

        if not stock:
            if quantity_change < 0:
                raise HTTPException(
                    status_code=400,
                    detail="Insufficient stock",
                )

            stock = Stock(
                organization_id=membership.organization_id,
                branch_id=data.branch_id,
                product_id=data.product_id,
                quantity=Decimal("0"),
                reorder_level=Decimal("0"),
            )

            db.add(stock)
            db.flush()

        new_quantity = (
            Decimal(str(stock.quantity)) + quantity_change
        )

        if new_quantity < 0:
            raise HTTPException(
                status_code=400,
                detail="Insufficient stock for this movement",
            )

        stock.quantity = new_quantity

        movement = StockMovement(
            organization_id=membership.organization_id,
            branch_id=data.branch_id,
            product_id=data.product_id,
            movement_type=movement_type,
            quantity=data.quantity,
            reference=data.reference,
            notes=data.notes,
            created_by=current_user.id,
        )

        db.add(movement)
        db.commit()
        db.refresh(movement)

        return movement

    except Exception:
        db.rollback()
        raise


@router.get(
    "/movements",
    response_model=list[StockMovementResponse],
)
def get_stock_movements(
    branch_id: str | None = None,
    product_id: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    membership: OrganizationMember = Depends(
        require_permission("stock.view")
    ),
):
    query = select(StockMovement).where(
        StockMovement.organization_id == membership.organization_id
    )

    if branch_id:
        query = query.where(
            StockMovement.branch_id == branch_id
        )

    if product_id:
        query = query.where(
            StockMovement.product_id == product_id
        )

    query = query.order_by(
        StockMovement.created_at.desc()
    ).limit(limit)

    return db.scalars(query).all()