from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ProductCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    code: str | None = Field(default=None, max_length=50)
    category_id: str | None = None
    supplier_id: str | None = None
    barcode: str | None = Field(default=None, max_length=100)
    description: str | None = None
    unit: str = Field(default="pcs", max_length=30)
    purchase_price: Decimal = Field(default=Decimal("0"), ge=0)
    selling_price: Decimal = Field(default=Decimal("0"), ge=0)
    branch_id: str | None = None
    opening_quantity: Decimal = Field(default=Decimal("0"), ge=0)
    reorder_level: Decimal = Field(default=Decimal("0"), ge=0)


class ProductUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    category_id: str | None = None
    supplier_id: str | None = None
    barcode: str | None = Field(default=None, max_length=100)
    description: str | None = None
    unit: str | None = Field(default=None, max_length=30)
    purchase_price: Decimal | None = Field(default=None, ge=0)
    selling_price: Decimal | None = Field(default=None, ge=0)
    reorder_level: Decimal | None = Field(default=None, ge=0)
    is_active: bool | None = None


class ProductResponse(BaseModel):
    id: str
    organization_id: str
    category_id: str | None
    supplier_id: str | None
    name: str
    code: str
    barcode: str | None
    description: str | None
    unit: str
    purchase_price: Decimal
    selling_price: Decimal
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
