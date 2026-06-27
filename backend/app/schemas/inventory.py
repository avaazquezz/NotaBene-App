"""
Pydantic v2 schemas for inventory & orders.

Separated into Input (strict validation) and Output (serialisation).
Follows DEVELOPMENT_GUIDE.md Section 11.7.
"""
from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


# ══════════════════════════════════════════════════════════════════════════════
# Batches — Input / Output
# ══════════════════════════════════════════════════════════════════════════════

class BatchCreate(BaseModel):
    """Body for POST /api/inventory/{item_id}/batches."""
    lot_number: str | None = Field(None, max_length=255)
    batch_number: str | None = Field(None, max_length=255)
    quantity: int = Field(0, ge=0)
    date_reception: date | None = None
    date_ouverture: date | None = None
    date_expiry: date | None = None
    conditions: str | None = Field(None, max_length=255)
    location: str | None = Field(None, max_length=255)
    notes: str | None = None


class BatchUpdate(BaseModel):
    """Body for PATCH /api/inventory/batches/{batch_id}."""
    quantity: int | None = Field(None, ge=0)
    date_ouverture: date | None = None
    conditions: str | None = Field(None, max_length=255)
    location: str | None = Field(None, max_length=255)
    notes: str | None = None
    status: str | None = None


class BatchOut(BaseModel):
    """Returned by batch endpoints."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    inventory_id: uuid.UUID
    lot_number: str | None = None
    batch_number: str | None = None
    quantity: int
    date_reception: date | None = None
    date_ouverture: date | None = None
    date_expiry: date | None = None
    conditions: str | None = None
    location: str | None = None
    status: str
    order_id: uuid.UUID | None = None
    notes: str | None = None
    created_at: datetime


# ══════════════════════════════════════════════════════════════════════════════
# Inventory — Input
# ══════════════════════════════════════════════════════════════════════════════

class InventoryCreate(BaseModel):
    """Body for POST /api/inventory."""
    name: str = Field(..., min_length=1, max_length=500)
    category: str | None = Field(None, max_length=255)
    supplier: str | None = Field(None, max_length=255)
    reference: str | None = Field(None, max_length=255)
    quantity: int = Field(0, ge=0)
    unit: str | None = Field(None, max_length=50)
    threshold: int = Field(2, ge=0)
    location: str | None = Field(None, max_length=255)
    lot: str | None = Field(None, max_length=255)
    batch: str | None = Field(None, max_length=255)
    conditions: str | None = Field(None, max_length=255)
    date_reception: date | None = None
    date_ouverture: date | None = None
    date_expiry: date | None = None
    notes: str | None = None

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Le nom ne peut pas \u00eatre vide.")
        return stripped


class InventoryUpdate(BaseModel):
    """Body for PATCH /api/inventory/{id}."""
    name: str | None = Field(None, max_length=500)
    category: str | None = Field(None, max_length=255)
    supplier: str | None = Field(None, max_length=255)
    reference: str | None = Field(None, max_length=255)
    quantity: int | None = Field(None, ge=0)
    unit: str | None = Field(None, max_length=50)
    threshold: int | None = Field(None, ge=0)
    location: str | None = Field(None, max_length=255)
    lot: str | None = Field(None, max_length=255)
    batch: str | None = Field(None, max_length=255)
    conditions: str | None = Field(None, max_length=255)
    date_reception: date | None = None
    date_ouverture: date | None = None
    date_expiry: date | None = None
    status: str | None = None
    notes: str | None = None


class AddLotRequest(BaseModel):
    """Body for PATCH /api/inventory/{id}/add-lot."""
    lot: str | None = Field(None, max_length=255)
    batch: str | None = Field(None, max_length=255)
    date_reception: date | None = None
    date_ouverture: date | None = None
    date_expiry: date | None = None
    quantity_to_add: int = Field(0, ge=0)


class ImportItem(BaseModel):
    """Single item row for POST /api/inventory/import."""
    name: str = Field(..., min_length=1, max_length=500)
    category: str | None = None
    supplier: str | None = None
    reference: str | None = None
    quantity: int = Field(0, ge=0)
    unit: str | None = None
    threshold: int = 2
    location: str | None = None
    lot: str | None = None
    batch: str | None = None
    conditions: str | None = None
    date_expiry: date | None = None


# ══════════════════════════════════════════════════════════════════════════════
# Inventory — Output
# ══════════════════════════════════════════════════════════════════════════════

class InventoryOut(BaseModel):
    """Returned by GET /api/inventory, GET /api/inventory/{id}, etc."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    team_id: uuid.UUID
    name: str
    category: str | None = None
    supplier: str | None = None
    reference: str | None = None
    quantity: int
    unit: str | None = None
    threshold: int
    location: str | None = None
    lot: str | None = None
    batch: str | None = None
    conditions: str | None = None
    date_reception: date | None = None
    date_ouverture: date | None = None
    date_expiry: date | None = None
    status: str
    notes: str | None = None
    created_by: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime
    batches: list[BatchOut] = Field(default_factory=list)


class InventoryPaginated(BaseModel):
    """Paginated list response."""
    items: list[InventoryOut]
    total: int
    page: int
    pages: int
    limit: int


class ImportResult(BaseModel):
    """Returned by POST /api/inventory/import."""
    imported: int
    skipped_duplicates: int
    errors: list[str] = Field(default_factory=list)


# ══════════════════════════════════════════════════════════════════════════════
# Orders — Input
# ══════════════════════════════════════════════════════════════════════════════

class OrderCreate(BaseModel):
    """Body for POST /api/orders."""
    product_name: str = Field(..., min_length=1, max_length=500)
    inventory_id: uuid.UUID | None = None
    supplier: str | None = Field(None, max_length=255)
    reference: str | None = Field(None, max_length=255)
    quantity: int = Field(1, ge=0)
    unit: str | None = Field(None, max_length=50)
    unit_price: float | None = Field(None, ge=0)
    status: str = "a_commander"
    urgency: str | None = None
    responsible: str | None = Field(None, max_length=255)
    order_date: date | None = None
    delivery_date: date | None = None
    link: str | None = Field(None, max_length=1000)
    notes: str | None = None

    @field_validator("product_name")
    @classmethod
    def name_not_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Le nom ne peut pas \u00eatre vide.")
        return stripped


class OrderUpdate(BaseModel):
    """Body for PATCH /api/orders/{id}."""
    product_name: str | None = Field(None, max_length=500)
    inventory_id: uuid.UUID | None = None
    supplier: str | None = Field(None, max_length=255)
    reference: str | None = Field(None, max_length=255)
    quantity: int | None = Field(None, ge=0)
    unit: str | None = Field(None, max_length=50)
    unit_price: float | None = Field(None, ge=0)
    status: str | None = None
    urgency: str | None = None
    responsible: str | None = Field(None, max_length=255)
    order_date: date | None = None
    delivery_date: date | None = None
    link: str | None = Field(None, max_length=1000)
    notes: str | None = None


class OrderReceiveRequest(BaseModel):
    """Body for POST /api/orders/{id}/receive."""
    quantity: int | None = Field(None, ge=0)
    lot: str | None = None
    expiry: date | None = None
    location: str | None = None


# ══════════════════════════════════════════════════════════════════════════════
# Orders — Output
# ══════════════════════════════════════════════════════════════════════════════

class OrderOut(BaseModel):
    """Returned by GET /api/orders, GET /api/orders/{id}, etc."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    team_id: uuid.UUID
    inventory_id: uuid.UUID | None = None
    product_name: str | None = None
    supplier: str | None = None
    reference: str | None = None
    quantity: int
    unit: str | None = None
    unit_price: float | None = None
    status: str
    urgency: str | None = None
    responsible: str | None = None
    order_date: date | None = None
    delivery_date: date | None = None
    received_at: datetime | None = None
    link: str | None = None
    notes: str | None = None
    created_by: uuid.UUID | None = None
    created_at: datetime


class OrderPaginated(BaseModel):
    """Paginated list response for orders."""
    items: list[OrderOut]
    total: int
    page: int
    pages: int
    limit: int
