from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class SupplierCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    code: str | None = Field(default=None, max_length=30)
    contact_person: str | None = Field(default=None, max_length=100)
    phone: str | None = Field(default=None, max_length=30)
    email: EmailStr | None = None
    address: str | None = Field(default=None, max_length=300)
    tax_number: str | None = Field(default=None, max_length=50)
    payment_terms: str = Field(default="Cash", min_length=2, max_length=30)
    notes: str | None = None


class SupplierUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    code: str | None = Field(default=None, max_length=30)
    contact_person: str | None = Field(default=None, max_length=100)
    phone: str | None = Field(default=None, max_length=30)
    email: EmailStr | None = None
    address: str | None = Field(default=None, max_length=300)
    tax_number: str | None = Field(default=None, max_length=50)
    payment_terms: str | None = Field(default=None, max_length=30)
    notes: str | None = None
    is_active: bool | None = None


class SupplierResponse(BaseModel):
    id: str
    organization_id: str
    name: str
    code: str
    contact_person: str | None
    phone: str | None
    email: str | None
    address: str | None
    tax_number: str | None
    payment_terms: str
    notes: str | None
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
