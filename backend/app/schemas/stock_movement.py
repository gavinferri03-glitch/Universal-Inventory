from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class StockMovementCreateRequest(BaseModel):
    branch_id: str
    product_id: str
    movement_type: str
    quantity: Decimal = Field(gt=0)
    reference: str | None = None
    notes: str | None = None


class StockMovementResponse(BaseModel):
    id: str
    organization_id: str
    branch_id: str
    product_id: str
    movement_type: str
    quantity: Decimal
    reference: str | None
    notes: str | None
    created_by: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)