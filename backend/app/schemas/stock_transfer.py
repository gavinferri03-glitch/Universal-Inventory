from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class StockTransferItemCreate(BaseModel):
    product_id: str
    quantity: Decimal = Field(gt=0)


class StockTransferCreateRequest(BaseModel):
    source_branch_id: str
    destination_branch_id: str
    items: list[StockTransferItemCreate] = Field(min_length=1)
    notes: str | None = None


class StockTransferItemResponse(BaseModel):
    id: str
    product_id: str
    quantity: Decimal

    model_config = ConfigDict(from_attributes=True)


class StockTransferResponse(BaseModel):
    id: str
    organization_id: str
    source_branch_id: str
    destination_branch_id: str
    reference: str
    notes: str | None
    status: str
    created_by: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)