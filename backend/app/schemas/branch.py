from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class BranchCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    city: str | None = Field(default=None, max_length=100)
    address: str | None = Field(default=None, max_length=300)
    phone: str | None = Field(default=None, max_length=30)
    email: str | None = Field(default=None, max_length=255)
    manager_name: str | None = Field(default=None, max_length=100)
    is_main: bool = False


class BranchUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    city: str | None = Field(default=None, max_length=100)
    address: str | None = Field(default=None, max_length=300)
    phone: str | None = Field(default=None, max_length=30)
    email: str | None = Field(default=None, max_length=255)
    manager_name: str | None = Field(default=None, max_length=100)
    is_main: bool | None = None
    is_active: bool | None = None


class BranchResponse(BaseModel):
    id: str
    organization_id: str
    name: str
    code: str
    city: str | None
    address: str | None
    phone: str | None
    email: str | None
    manager_name: str | None
    is_main: bool
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
