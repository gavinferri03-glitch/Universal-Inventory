from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class SaleItemCreate(BaseModel):
    product_id: str
    quantity: Decimal = Field(gt=0)


class SaleCreateRequest(BaseModel):
    branch_id: str
    items: list[SaleItemCreate] = Field(min_length=1)
    discount_amount: Decimal = Field(default=Decimal("0"), ge=0)
    paid_amount: Decimal = Field(default=Decimal("0"), ge=0)
    notes: str | None = None


class SalePaymentRequest(BaseModel):
    paid_amount: Decimal = Field(ge=0)


class SaleItemResponse(BaseModel):
    id: str
    product_id: str
    quantity: Decimal
    unit_price: Decimal
    line_total: Decimal

    model_config = ConfigDict(from_attributes=True)


class SaleResponse(BaseModel):
    id: str
    organization_id: str
    branch_id: str
    reference: str
    subtotal: Decimal
    tax_amount: Decimal
    discount_amount: Decimal
    total_amount: Decimal
    paid_amount: Decimal
    payment_status: str
    status: str
    notes: str | None
    created_by: str | None
    created_at: datetime
    items: list[SaleItemResponse]

    model_config = ConfigDict(from_attributes=True)
