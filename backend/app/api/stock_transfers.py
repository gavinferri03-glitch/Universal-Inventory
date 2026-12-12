import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.api.permissions import require_permission

from app.models.membership import OrganizationMember
from app.models.branch import Branch
from app.models.product import Product
from app.models.stock import Stock
from app.models.stock_movement import StockMovement
from app.models.stock_transfer import StockTransfer, StockTransferItem

from app.schemas.stock_transfer import (
    StockTransferCreateRequest,
    StockTransferResponse,
)

router = APIRouter(
    prefix="/stock-transfers",
    tags=["Stock Transfers"],
)


# --------------------------------------------------
# CREATE STOCK TRANSFER
# --------------------------------------------------

@router.post(
    "/",
    response_model=StockTransferResponse,
    status_code=201,
)
def create_stock_transfer(
    data: StockTransferCreateRequest,
    db: Session = Depends(get_db),
    membership: OrganizationMember = Depends(
        require_permission("stock.transfer")
    ),
):
    organization_id = membership.organization_id

    if data.source_branch_id == data.destination_branch_id:
        raise HTTPException(
            status_code=400,
            detail="Source and destination branches must be different",
        )

    if not data.items:
        raise HTTPException(
            status_code=400,
            detail="At least one product is required",
        )

    # Combine duplicate product entries.
    quantities = {}

    for item in data.items:
        quantities[item.product_id] = (
            quantities.get(item.product_id, Decimal("0"))
            + item.quantity
        )

    try:
        # Lock both branches in a consistent order.
        branch_ids = sorted([
            data.source_branch_id,
            data.destination_branch_id,
        ])

        branches = db.scalars(
            select(Branch)
            .where(
                Branch.id.in_(branch_ids),
                Branch.organization_id == organization_id,
                Branch.is_active.is_(True),
            )
            .order_by(Branch.id)
            .with_for_update()
        ).all()

        if len(branches) != 2:
            raise HTTPException(
                status_code=404,
                detail="One or both active branches were not found",
            )

        # Validate all products belong to this business.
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

        reference = f"TRF-{uuid.uuid4().hex[:12].upper()}"

        transfer = StockTransfer(
            organization_id=organization_id,
            source_branch_id=data.source_branch_id,
            destination_branch_id=data.destination_branch_id,
            reference=reference,
            notes=data.notes,
            status="completed",
        )

        db.add(transfer)
        db.flush()

        # Process products in a consistent order.
        for product_id in sorted(quantities.keys()):
            quantity = quantities[product_id]

            source_stock = db.scalar(
                select(Stock)
                .where(
                    Stock.organization_id == organization_id,
                    Stock.branch_id == data.source_branch_id,
                    Stock.product_id == product_id,
                )
                .with_for_update()
            )

            if not source_stock:
                raise HTTPException(
                    status_code=400,
                    detail=f"No source stock found for product {product_id}",
                )

            if Decimal(str(source_stock.quantity)) < quantity:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient stock for product {product_id}",
                )

            destination_stock = db.scalar(
                select(Stock)
                .where(
                    Stock.organization_id == organization_id,
                    Stock.branch_id == data.destination_branch_id,
                    Stock.product_id == product_id,
                )
                .with_for_update()
            )

            # Deduct from source branch.
            source_stock.quantity = (
                Decimal(str(source_stock.quantity)) - quantity
            )

            # Add to destination branch.
            if destination_stock:
                destination_stock.quantity = (
                    Decimal(str(destination_stock.quantity)) + quantity
                )
            else:
                destination_stock = Stock(
                    organization_id=organization_id,
                    branch_id=data.destination_branch_id,
                    product_id=product_id,
                    quantity=quantity,
                    reorder_level=Decimal("0"),
                )
                db.add(destination_stock)

            # Record transfer item.
            transfer_item = StockTransferItem(
                transfer_id=transfer.id,
                product_id=product_id,
                quantity=quantity,
            )
            db.add(transfer_item)

            # Record source movement.
            db.add(
                StockMovement(
                    organization_id=organization_id,
                    branch_id=data.source_branch_id,
                    product_id=product_id,
                    movement_type="transfer_out",
                    quantity=quantity,
                    reference=reference,
                    notes="Stock transferred to another branch",
                )
            )

            # Record destination movement.
            db.add(
                StockMovement(
                    organization_id=organization_id,
                    branch_id=data.destination_branch_id,
                    product_id=product_id,
                    movement_type="transfer_in",
                    quantity=quantity,
                    reference=reference,
                    notes="Stock received from another branch",
                )
            )

        db.commit()
        db.refresh(transfer)

        return transfer

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# VIEW TRANSFER HISTORY
# --------------------------------------------------

@router.get(
    "/",
    response_model=list[StockTransferResponse],
)
def get_stock_transfers(
    db: Session = Depends(get_db),
    membership: OrganizationMember = Depends(
        require_permission("stock.view")
    ),
):
    query = (
        select(StockTransfer)
        .where(
            StockTransfer.organization_id == membership.organization_id
        )
        .order_by(StockTransfer.created_at.desc())
    )

    return db.scalars(query).all()