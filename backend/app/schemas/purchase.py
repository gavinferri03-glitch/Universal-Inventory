from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PurchaseItemCreate(BaseModel):
    product_id: str
    quantity: Decimal = Field(gt=0)
    unit_cost: Decimal = Field(ge=0)


class PurchaseCreateRequest(BaseModel):
    branch_id: str
    supplier_id: str
    items: list[PurchaseItemCreate] = Field(min_length=1)
    notes: str | None = None


class PurchasePaymentRequest(BaseModel):
    paid_amount: Decimal = Field(ge=0)


class PurchaseItemResponse(BaseModel):
    id: str
    product_id: str
    quantity: Decimal
    unit_cost: Decimal
    line_total: Decimal

    model_config = ConfigDict(from_attributes=True)


class PurchaseResponse(BaseModel):
    id: str
    organization_id: str
    branch_id: str
    supplier_id: str
    reference: str
    total_amount: Decimal
    paid_amount: Decimal
    payment_status: str
    status: str
    notes: str | None
    created_by: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)