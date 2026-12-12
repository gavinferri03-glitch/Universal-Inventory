from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class StockUpdateRequest(BaseModel):
    reorder_level: Decimal = Field(ge=0)

class StockInitializeRequest(BaseModel):
    branch_id: str
    product_id: str
    reorder_level: Decimal = Field(ge=0)

class StockResponse(BaseModel):
    id: str
    organization_id: str
    branch_id: str
    product_id: str
    quantity: Decimal
    reorder_level: Decimal
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class LowStockResponse(BaseModel):
    product_id: str
    branch_id: str
    quantity: Decimal
    reorder_level: Decimal