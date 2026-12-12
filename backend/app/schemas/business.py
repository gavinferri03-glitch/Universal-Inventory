
from datetime import datetime

from pydantic import BaseModel, Field


class BusinessCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=150)


class BusinessResponse(BaseModel):
    id: str
    name: str
    slug: str
    role: str
    created_at: datetime


class BusinessListResponse(BaseModel):
    businesses: list[BusinessResponse]
    total: int


class BusinessSwitchRequest(BaseModel):
    organization_id: str
