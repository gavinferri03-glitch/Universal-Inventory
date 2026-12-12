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


class Sale(Base):
    __tablename__ = "sales"

    __table_args__ = (
        CheckConstraint(
            "subtotal >= 0",
            name="ck_sale_subtotal_nonnegative",
        ),
        CheckConstraint(
            "tax_amount >= 0",
            name="ck_sale_tax_nonnegative",
        ),
        CheckConstraint(
            "discount_amount >= 0",
            name="ck_sale_discount_nonnegative",
        ),
        CheckConstraint(
            "total_amount >= 0",
            name="ck_sale_total_nonnegative",
        ),
        CheckConstraint(
            "paid_amount >= 0",
            name="ck_sale_paid_nonnegative",
        ),
        CheckConstraint(
            "paid_amount <= total_amount",
            name="ck_sale_paid_not_over_total",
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

    reference: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True,
    )

    subtotal: Mapped[float] = mapped_column(
        Numeric(14, 2),
        nullable=False,
    )

    tax_amount: Mapped[float] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=0,
    )

    discount_amount: Mapped[float] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=0,
    )

    total_amount: Mapped[float] = mapped_column(
        Numeric(14, 2),
        nullable=False,
    )

    paid_amount: Mapped[float] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=0,
    )

    payment_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="unpaid",
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="completed",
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


class SaleItem(Base):
    __tablename__ = "sale_items"

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="ck_sale_item_quantity_positive",
        ),
        CheckConstraint(
            "unit_price >= 0",
            name="ck_sale_item_price_nonnegative",
        ),
        CheckConstraint(
            "line_total >= 0",
            name="ck_sale_item_total_nonnegative",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )

    sale_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("sales.id"),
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

    unit_price: Mapped[float] = mapped_column(
        Numeric(14, 2),
        nullable=False,
    )

    line_total: Mapped[float] = mapped_column(
        Numeric(14, 2),
        nullable=False,
    )