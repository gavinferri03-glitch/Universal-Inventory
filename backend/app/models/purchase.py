import uuid

from sqlalchemy import (
    String,
    DateTime,
    ForeignKey,
    Numeric,
    Text,
    CheckConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class Purchase(Base):
    __tablename__ = "purchases"

    __table_args__ = (
        CheckConstraint(
            "total_amount >= 0",
            name="ck_purchase_total_nonnegative",
        ),
        CheckConstraint(
            "paid_amount >= 0",
            name="ck_purchase_paid_nonnegative",
        ),
        CheckConstraint(
            "paid_amount <= total_amount",
            name="ck_purchase_paid_not_over_total",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )

    organization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("organizations.id"),
        nullable=False,
        index=True,
    )

    branch_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("branches.id"),
        nullable=False,
        index=True,
    )

    supplier_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("suppliers.id"),
        nullable=False,
        index=True,
    )

    reference: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True,
    )

    total_amount: Mapped[float] = mapped_column(
        Numeric(14, 2),
        default=0,
        nullable=False,
    )

    paid_amount: Mapped[float] = mapped_column(
        Numeric(14, 2),
        default=0,
        nullable=False,
    )

    payment_status: Mapped[str] = mapped_column(
        String(20),
        default="unpaid",
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="draft",
        nullable=False,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_by: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("users.id"),
        nullable=True,
    )

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class PurchaseItem(Base):
    __tablename__ = "purchase_items"

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="ck_purchase_item_quantity_positive",
        ),
        CheckConstraint(
            "unit_cost >= 0",
            name="ck_purchase_item_cost_nonnegative",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )

    purchase_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("purchases.id"),
        nullable=False,
        index=True,
    )

    product_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("products.id"),
        nullable=False,
        index=True,
    )

    quantity: Mapped[float] = mapped_column(
        Numeric(14, 3),
        nullable=False,
    )

    unit_cost: Mapped[float] = mapped_column(
        Numeric(14, 2),
        nullable=False,
    )

    line_total: Mapped[float] = mapped_column(
        Numeric(14, 2),
        nullable=False,
    )