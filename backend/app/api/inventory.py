"""
Inventory & Orders API — thin routes.

Stock management, orders, CSV/Excel import, low stock alerts.
Follows DEVELOPMENT_GUIDE.md Section 11.1 (thin routes).
"""

import math
import uuid
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.exceptions import (
    AuthorizationException,
    ResourceNotFoundException,
    ValidationException,
)
from app.models.inventory import Inventory
from app.models.inventory_batch import InventoryBatch
from app.models.order import Order
from app.models.user import User
from app.repositories.inventory_repo import (
    InventoryBatchRepository,
    InventoryRepository,
    OrderRepository,
    _compute_batch_status,
)
from app.schemas.inventory import (
    AddLotRequest,
    BatchCreate,
    BatchOut,
    BatchUpdate,
    ImportItem,
    ImportResult,
    InventoryCreate,
    InventoryOut,
    InventoryPaginated,
    InventoryUpdate,
    OrderCreate,
    OrderOut,
    OrderPaginated,
    OrderReceiveRequest,
    OrderUpdate,
)

router = APIRouter(prefix="/api", tags=["inventory"])


# ── Status auto-calculation ───────────────────────────────────────────────────

def compute_status(
    date_expiry: date | None,
    date_ouverture: date | None,
) -> str:
    """Auto-calculate inventory status from dates per Branch 7 spec.

    Priority: expiry (expired / near expiry) > ouverture > default "Neuf".
    """
    if date_expiry:
        diff = (date_expiry - date.today()).days
        if diff < 0:
            return "Expir\u00e9"
        if diff <= 14:
            return "Proche p\u00e9remption"
    if date_ouverture:
        return "Ouvert"
    return "Neuf"


# ── Dependency helpers ────────────────────────────────────────────────────────

def _inv_repo(db: AsyncSession = Depends(get_db)) -> InventoryRepository:
    return InventoryRepository(db)


def _order_repo(db: AsyncSession = Depends(get_db)) -> OrderRepository:
    return OrderRepository(db)


def _batch_repo(db: AsyncSession = Depends(get_db)) -> InventoryBatchRepository:
    return InventoryBatchRepository(db)


async def _get_inventory_item(
    item_id: uuid.UUID,
    repo: InventoryRepository = Depends(_inv_repo),
    user: User = Depends(get_current_user),
) -> Inventory:
    """Fetch inventory item scoped to team; raise 404 if missing."""
    item = await repo.get_for_team(item_id, user.team_id)
    if item is None:
        raise ResourceNotFoundException("Article d'inventaire")
    return item


async def _get_order(
    order_id: uuid.UUID,
    repo: OrderRepository = Depends(_order_repo),
    user: User = Depends(get_current_user),
) -> Order:
    """Fetch order scoped to team; raise 404 if missing."""
    order = await repo.get_for_team(order_id, user.team_id)
    if order is None:
        raise ResourceNotFoundException("Commande")
    return order


# ── Inventory CRUD ────────────────────────────────────────────────────────────

@router.get("/inventory", response_model=InventoryPaginated)
async def list_inventory(
    category: str | None = Query(None),
    status: str | None = Query(None),
    search: str | None = Query(None),
    show_exhausted: bool = Query(False),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    repo: InventoryRepository = Depends(_inv_repo),
    user: User = Depends(get_current_user),
) -> InventoryPaginated:
    """List inventory items with optional filters + pagination."""
    skip = (page - 1) * limit
    items, total = await repo.list_for_team(
        user.team_id,
        category=category,
        status=status,
        search=search,
        show_exhausted=show_exhausted,
        skip=skip,
        limit=limit,
    )

    # Recalculate status on-the-fly for each item
    for item in items:
        item.status = compute_status(item.date_expiry, item.date_ouverture)

    return InventoryPaginated(
        items=[InventoryOut.model_validate(i) for i in items],
        total=total,
        page=page,
        pages=max(1, math.ceil(total / limit)),
        limit=limit,
    )


@router.post(
    "/inventory",
    status_code=status.HTTP_201_CREATED,
    response_model=InventoryOut,
)
async def create_inventory(
    body: InventoryCreate,
    repo: InventoryRepository = Depends(_inv_repo),
    user: User = Depends(get_current_user),
) -> InventoryOut:
    """Create a new inventory item. Status is auto-calculated from dates."""
    data = body.model_dump()
    data["team_id"] = user.team_id
    data["created_by"] = user.id
    data["status"] = compute_status(body.date_expiry, body.date_ouverture)

    item = await repo.create(data)
    await repo.db.refresh(item, attribute_names=["batches"])
    return InventoryOut.model_validate(item)


@router.get("/inventory/alerts", response_model=list[InventoryOut])
async def inventory_alerts(
    repo: InventoryRepository = Depends(_inv_repo),
    user: User = Depends(get_current_user),
) -> list[InventoryOut]:
    """Return items needing attention (low stock, near/expired)."""
    items = await repo.get_alerts(user.team_id)

    for item in items:
        item.status = compute_status(item.date_expiry, item.date_ouverture)

    return [InventoryOut.model_validate(i) for i in items]


@router.get("/inventory/{item_id}", response_model=InventoryOut)
async def get_inventory(
    item: Inventory = Depends(_get_inventory_item),
) -> InventoryOut:
    """Get a single inventory item by ID."""
    item.status = compute_status(item.date_expiry, item.date_ouverture)
    return InventoryOut.model_validate(item)


# ── Inventory Batches — Patch/Delete ─────────────────────────────────────────
# NOTE: these routes MUST be declared before PATCH/DELETE /inventory/{item_id}
# so FastAPI matches the literal segment "batches" before the {item_id} capture.

@router.patch("/inventory/batches/{batch_id}", response_model=BatchOut)
async def update_batch(
    batch_id: uuid.UUID,
    body: BatchUpdate,
    inv_repo: InventoryRepository = Depends(_inv_repo),
    batch_repo: InventoryBatchRepository = Depends(_batch_repo),
    user: User = Depends(get_current_user),
) -> BatchOut:
    """Update a batch (quantity, dates, conditions, etc.)."""
    batch = await batch_repo.get_by_id(batch_id)
    if batch is None:
        raise ResourceNotFoundException("Lot")
    # Verify the parent inventory item belongs to user's team
    item = await inv_repo.get_for_team(batch.inventory_id, user.team_id)
    if item is None:
        raise AuthorizationException()

    data = body.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(batch, k, v)
    # Recompute status if dates changed
    if "date_expiry" in data or "date_ouverture" in data:
        batch.status = _compute_batch_status(batch.date_expiry, batch.date_ouverture)

    await inv_repo.db.flush()
    await inv_repo.db.refresh(batch)
    await batch_repo.recompute_inventory_quantity(batch.inventory_id, inv_repo)
    await inv_repo.db.flush()
    return BatchOut.model_validate(batch)


@router.delete("/inventory/batches/{batch_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_batch(
    batch_id: uuid.UUID,
    inv_repo: InventoryRepository = Depends(_inv_repo),
    batch_repo: InventoryBatchRepository = Depends(_batch_repo),
    user: User = Depends(get_current_user),
):
    """Mark a batch as Agotado (quantity=0). Preserves history."""
    batch = await batch_repo.get_by_id(batch_id)
    if batch is None:
        raise ResourceNotFoundException("Lot")
    item = await inv_repo.get_for_team(batch.inventory_id, user.team_id)
    if item is None:
        raise AuthorizationException()

    batch.status = "Agotado"
    batch.quantity = 0
    await inv_repo.db.flush()
    await batch_repo.recompute_inventory_quantity(batch.inventory_id, inv_repo)
    await inv_repo.db.flush()
    return Response(status_code=204)


@router.patch("/inventory/{item_id}", response_model=InventoryOut)
async def update_inventory(
    body: InventoryUpdate,
    repo: InventoryRepository = Depends(_inv_repo),
    item: Inventory = Depends(_get_inventory_item),
) -> InventoryOut:
    """Update an inventory item. Status is auto-recalculated."""
    data = body.model_dump(exclude_unset=True)

    effective_expiry = data.get("date_expiry")
    if effective_expiry is None:
        if "date_expiry" not in data:
            effective_expiry = item.date_expiry

    effective_ouverture = data.get("date_ouverture")
    if effective_ouverture is None and "date_ouverture" not in data:
        effective_ouverture = item.date_ouverture

    data["status"] = compute_status(effective_expiry, effective_ouverture)

    updated = await repo.update(item.id, data)
    await repo.db.refresh(updated, attribute_names=["batches"])
    return InventoryOut.model_validate(updated)


@router.delete("/inventory/{item_id}")
async def delete_inventory(
    repo: InventoryRepository = Depends(_inv_repo),
    item: Inventory = Depends(_get_inventory_item),
):
    """Delete an inventory item."""
    await repo.delete(item.id)
    return Response(status_code=204)


# ── Inventory — Bulk Import ───────────────────────────────────────────────────

@router.post(
    "/inventory/import",
    status_code=status.HTTP_201_CREATED,
    response_model=ImportResult,
)
async def import_inventory(
    body: list[ImportItem],
    repo: InventoryRepository = Depends(_inv_repo),
    user: User = Depends(get_current_user),
) -> ImportResult:
    """Bulk-import inventory items (JSON array from the import wizard).

    Duplicates detected by name + supplier + reference.
    Each duplicate is skipped with a message.
    """
    if not body:
        raise ValidationException("Aucun article \u00e0 importer.")

    imported: int = 0
    skipped: int = 0
    errors: list[str] = []

    for idx, item_data in enumerate(body):
        try:
            name = item_data.name.strip()
            supplier = item_data.supplier.strip() if item_data.supplier else None
            reference = item_data.reference.strip() if item_data.reference else None

            dups = await repo.find_duplicates(user.team_id, name, supplier, reference)
            if dups:
                skipped += 1
                errors.append(
                    f"Ligne {idx + 1}: doublon de \u00ab {name} \u00bb "
                    f"(fournisseur: {supplier or 'N/A'}, r\u00e9f: {reference or 'N/A'})."
                )
                continue

            obj_data = item_data.model_dump()
            obj_data["team_id"] = user.team_id
            obj_data["created_by"] = user.id
            obj_data["status"] = compute_status(
                item_data.date_expiry, None,
            )

            await repo.create(obj_data)
            imported += 1

        except Exception as exc:
            skipped += 1
            errors.append(f"Ligne {idx + 1}: {exc}")

    return ImportResult(
        imported=imported,
        skipped_duplicates=skipped,
        errors=errors,
    )


# ── Inventory — Add Lot ───────────────────────────────────────────────────────

@router.patch("/inventory/{item_id}/add-lot", response_model=InventoryOut)
async def add_lot(
    body: AddLotRequest,
    repo: InventoryRepository = Depends(_inv_repo),
    item: Inventory = Depends(_get_inventory_item),
) -> InventoryOut:
    """Add a lot to an existing inventory item (increment quantity, update lot fields)."""
    item.quantity += body.quantity_to_add

    if body.lot is not None:
        item.lot = body.lot
    if body.batch is not None:
        item.batch = body.batch
    if body.date_reception is not None:
        item.date_reception = body.date_reception
    if body.date_ouverture is not None:
        item.date_ouverture = body.date_ouverture
    if body.date_expiry is not None:
        item.date_expiry = body.date_expiry

    item.status = compute_status(item.date_expiry, item.date_ouverture)

    updates = {
        "quantity": item.quantity,
        "lot": item.lot,
        "batch": item.batch,
        "date_reception": item.date_reception,
        "date_ouverture": item.date_ouverture,
        "date_expiry": item.date_expiry,
        "status": item.status,
    }
    updated = await repo.update(item.id, updates)
    await repo.db.refresh(updated, attribute_names=["batches"])
    return InventoryOut.model_validate(updated)


# ── Orders CRUD ───────────────────────────────────────────────────────────────

@router.get("/orders", response_model=OrderPaginated)
async def list_orders(
    st: str | None = Query(None, alias="status"),
    search: str | None = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    repo: OrderRepository = Depends(_order_repo),
    user: User = Depends(get_current_user),
) -> OrderPaginated:
    """List orders with optional status filter + pagination."""
    skip = (page - 1) * limit
    items, total = await repo.list_for_team(
        user.team_id,
        status=st,
        search=search,
        skip=skip,
        limit=limit,
    )
    return OrderPaginated(
        items=[OrderOut.model_validate(i) for i in items],
        total=total,
        page=page,
        pages=max(1, math.ceil(total / limit)),
        limit=limit,
    )


@router.post(
    "/orders",
    status_code=status.HTTP_201_CREATED,
    response_model=OrderOut,
)
async def create_order(
    body: OrderCreate,
    repo: OrderRepository = Depends(_order_repo),
    user: User = Depends(get_current_user),
) -> OrderOut:
    """Create a new order."""
    data = body.model_dump()
    data["team_id"] = user.team_id
    data["created_by"] = user.id

    order = await repo.create(data)
    return OrderOut.model_validate(order)


@router.patch("/orders/{order_id}", response_model=OrderOut)
async def update_order(
    body: OrderUpdate,
    repo: OrderRepository = Depends(_order_repo),
    order: Order = Depends(_get_order),
) -> OrderOut:
    """Update an order."""
    data = body.model_dump(exclude_unset=True)
    updated = await repo.update(order.id, data)
    return OrderOut.model_validate(updated)


@router.delete("/orders/{order_id}")
async def delete_order(
    repo: OrderRepository = Depends(_order_repo),
    order: Order = Depends(_get_order),
):
    """Delete an order."""
    await repo.delete(order.id)
    return Response(status_code=204)


# ── Orders — Receive ──────────────────────────────────────────────────────────

@router.post("/orders/{order_id}/receive", response_model=OrderOut)
async def receive_order(
    body: OrderReceiveRequest,
    order_repo: OrderRepository = Depends(_order_repo),
    inv_repo: InventoryRepository = Depends(_inv_repo),
    batch_repo: InventoryBatchRepository = Depends(_batch_repo),
    order: Order = Depends(_get_order),
    user: User = Depends(get_current_user),
) -> OrderOut:
    """Mark an order as received.

    If *inventory_id* is set, creates an InventoryBatch with the received
    goods and recomputes the parent inventory item's total quantity.
    """
    order.status = "recu"
    order.received_at = datetime.now(timezone.utc)

    if body.quantity:
        order.quantity = body.quantity

    updates = {
        "status": order.status,
        "received_at": order.received_at,
        "quantity": order.quantity,
    }

    if order.inventory_id:
        inv_item = await inv_repo.get_for_team(order.inventory_id, order.team_id)
        if inv_item:
            batch_data: dict = {
                "lot_number": body.lot,
                "quantity": body.quantity or order.quantity,
                "date_expiry": body.expiry,
                "location": body.location,
                "order_id": order.id,
            }
            # Remove None values so model defaults apply
            batch_data = {k: v for k, v in batch_data.items() if v is not None}
            await batch_repo.create_batch(inv_item.id, batch_data, created_by=user.id)
            await batch_repo.recompute_inventory_quantity(inv_item.id, inv_repo)

    updated = await order_repo.update(order.id, updates)
    return OrderOut.model_validate(updated)


# ── Inventory Batches — List / Create ────────────────────────────────────────

@router.get("/inventory/{item_id}/batches", response_model=list[BatchOut])
async def list_batches(
    show_exhausted: bool = Query(False),
    batch_repo: InventoryBatchRepository = Depends(_batch_repo),
    item: Inventory = Depends(_get_inventory_item),
) -> list[BatchOut]:
    """List all batches for an inventory item."""
    batches = await batch_repo.list_for_item(item.id, show_exhausted=show_exhausted)
    return [BatchOut.model_validate(b) for b in batches]


@router.post(
    "/inventory/{item_id}/batches",
    status_code=status.HTTP_201_CREATED,
    response_model=BatchOut,
)
async def create_batch(
    body: BatchCreate,
    inv_repo: InventoryRepository = Depends(_inv_repo),
    batch_repo: InventoryBatchRepository = Depends(_batch_repo),
    item: Inventory = Depends(_get_inventory_item),
    user: User = Depends(get_current_user),
) -> BatchOut:
    """Create a new batch for an inventory item and recompute total quantity."""
    data = body.model_dump(exclude_unset=True)
    batch = await batch_repo.create_batch(item.id, data, created_by=user.id)
    await batch_repo.recompute_inventory_quantity(item.id, inv_repo)
    await inv_repo.db.flush()
    await inv_repo.db.refresh(batch)
    return BatchOut.model_validate(batch)


# ── Inventory Batches — Update / Delete ──────────────────────────────────────

@router.patch("/inventory/batches/{batch_id}", response_model=BatchOut)
async def update_batch(
    batch_id: uuid.UUID,
    body: BatchUpdate,
    inv_repo: InventoryRepository = Depends(_inv_repo),
    batch_repo: InventoryBatchRepository = Depends(_batch_repo),
    user: User = Depends(get_current_user),
) -> BatchOut:
    """Update a batch (quantity, dates, conditions, etc.) and recompute total."""
    batch = await batch_repo.get_by_id(batch_id)
    if batch is None:
        raise ResourceNotFoundException("Lot")
    item = await inv_repo.get_for_team(batch.inventory_id, user.team_id)
    if item is None:
        raise AuthorizationException()

    data = body.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(batch, k, v)
    if "date_expiry" in data or "date_ouverture" in data:
        batch.status = _compute_batch_status(batch.date_expiry, batch.date_ouverture)

    await inv_repo.db.flush()
    await batch_repo.recompute_inventory_quantity(batch.inventory_id, inv_repo)
    await inv_repo.db.flush()
    await inv_repo.db.refresh(batch)
    return BatchOut.model_validate(batch)


@router.delete("/inventory/batches/{batch_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_batch(
    batch_id: uuid.UUID,
    inv_repo: InventoryRepository = Depends(_inv_repo),
    batch_repo: InventoryBatchRepository = Depends(_batch_repo),
    user: User = Depends(get_current_user),
):
    """Soft-delete: mark batch as Agotado (quantity=0). Preserves history."""
    batch = await batch_repo.get_by_id(batch_id)
    if batch is None:
        raise ResourceNotFoundException("Lot")
    item = await inv_repo.get_for_team(batch.inventory_id, user.team_id)
    if item is None:
        raise AuthorizationException()

    batch.status = "Agotado"
    batch.quantity = 0
    await inv_repo.db.flush()
    await batch_repo.recompute_inventory_quantity(batch.inventory_id, inv_repo)
    return Response(status_code=204)


# ── Cross-Traceability (8D) ───────────────────────────────────────────────────

@router.get("/inventory/{item_id}/experiments")
async def get_linked_experiments(
    batch_repo: InventoryBatchRepository = Depends(_batch_repo),
    item: Inventory = Depends(_get_inventory_item),
    user: User = Depends(get_current_user),
) -> list[dict]:
    """Return experiments that used this inventory item (via products_used JSONB)."""
    return await batch_repo.get_linked_experiments(item.id, user.team_id)
