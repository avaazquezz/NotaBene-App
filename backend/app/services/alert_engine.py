"""
Alert Engine — automatic alert generation via APScheduler.

Runs every 6 hours, scans all teams for actionable conditions:
  - Inventory: stock below threshold, near-expiry (≤14 days), expired
  - Orders: overdue delivery (past expected date, not received)
  - Animals: weaning overdue (>21 days old, still Nouveau-né/À sevrer)

Deduplication: each auto-alert carries a deterministic ``alert_key``
computed from (team_id, category, source_entity_id). If an open alert
with that key already exists it is updated rather than duplicated.

Start the scheduler by calling ``start()`` once from the FastAPI lifespan.
"""
from __future__ import annotations

import hashlib
import logging
import uuid
from datetime import date, datetime, timedelta, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal

logger = logging.getLogger(__name__)

_scheduler: AsyncIOScheduler | None = None

# Health tracking — exposed via /api/admin/system
last_run_at: datetime | None = None
last_run_error: str | None = None
last_run_alerts_created: int = 0


# ── Public API ────────────────────────────────────────────────────────────────

def start() -> None:
    """Start the background scheduler. Call once from the FastAPI lifespan."""
    global _scheduler
    if _scheduler and _scheduler.running:
        return
    _scheduler = AsyncIOScheduler(timezone="UTC")
    _scheduler.add_job(
        run_all_checks,
        trigger="interval",
        hours=6,
        id="alert_engine",
        replace_existing=True,
        next_run_time=datetime.now(timezone.utc),  # run immediately on startup
    )
    _scheduler.start()
    logger.info("Alert engine started (interval=6h)")


def stop() -> None:
    """Graceful shutdown — called from FastAPI lifespan teardown."""
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Alert engine stopped")


# ── Main runner ────────────────────────────────────────────────────────────────

async def run_all_checks() -> None:
    """Execute all alert checks across all teams in a single DB session."""
    global last_run_at, last_run_error, last_run_alerts_created
    last_run_error = None
    last_run_alerts_created = 0
    logger.info("Alert engine — running checks")
    try:
        async with AsyncSessionLocal() as db:
            c1 = await _check_inventory(db)
            c2 = await _check_orders(db)
            c3 = await _check_animals(db)
            await db.commit()
        last_run_alerts_created = c1 + c2 + c3
        last_run_at = datetime.now(timezone.utc)
        logger.info("Alert engine — checks complete (alerts created: %d)", last_run_alerts_created)
    except Exception as exc:
        last_run_error = str(exc)
        logger.exception("Alert engine — unhandled error during check run")


# ── Check: Inventory ──────────────────────────────────────────────────────────

async def _check_inventory(db: AsyncSession) -> int:
    from app.models.inventory import Inventory

    today = date.today()
    near_expiry_limit = today + timedelta(days=14)

    result = await db.execute(select(Inventory).where(Inventory.quantity >= 0))
    items: list[Inventory] = list(result.scalars().all())

    created = 0

    for item in items:
        # Low stock
        if item.quantity <= item.threshold:
            await _upsert_alert(
                db,
                team_id=item.team_id,
                title=f"Stock bas : {item.name}",
                message=(
                    f"L'article « {item.name} » ({item.category or 'inventaire'}) "
                    f"est en dessous du seuil minimum ({item.quantity} {item.unit or ''} ≤ {item.threshold})."
                ),
                level="warning",
                priority="medium",
                category="stock_bas",
                source=str(item.id),
                alert_key=_make_key(item.team_id, "stock_bas", item.id),
                source_type="inventory",
            )
            created += 1

        # Near expiry
        if item.date_expiry and today <= item.date_expiry <= near_expiry_limit:
            days_left = (item.date_expiry - today).days
            await _upsert_alert(
                db,
                team_id=item.team_id,
                title=f"Péremption imminente : {item.name}",
                message=(
                    f"« {item.name} » expire dans {days_left} jour(s) "
                    f"(lot {item.lot or 'N/A'}, le {item.date_expiry.isoformat()})."
                ),
                level="warning",
                priority="high",
                category="peremption",
                source=str(item.id),
                alert_key=_make_key(item.team_id, "peremption", item.id),
                source_type="inventory",
            )
            created += 1

        # Expired
        if item.date_expiry and item.date_expiry < today:
            await _upsert_alert(
                db,
                team_id=item.team_id,
                title=f"Article expiré : {item.name}",
                message=(
                    f"« {item.name} » a expiré le {item.date_expiry.isoformat()} "
                    f"(lot {item.lot or 'N/A'}). Veuillez le retirer de l'inventaire."
                ),
                level="critical",
                priority="high",
                category="expire",
                source=str(item.id),
                alert_key=_make_key(item.team_id, "expire", item.id),
                source_type="inventory",
            )
            created += 1

    # Batch-level expiry checks (Ola 3 introduced inventory_batches)
    try:
        from app.models.inventory_batch import InventoryBatch
        from app.models.inventory import Inventory
        batch_result = await db.execute(
            select(InventoryBatch).where(
                InventoryBatch.status != "Agotado",
                InventoryBatch.date_expiry.isnot(None),
            )
        )
        batches = list(batch_result.scalars().all())

        for batch in batches:
            inv_result = await db.execute(
                select(Inventory).where(Inventory.id == batch.inventory_id)
            )
            parent = inv_result.scalar_one_or_none()
            if not parent:
                continue

            if batch.date_expiry < today:
                await _upsert_alert(
                    db,
                    team_id=parent.team_id,
                    title=f"Lot expiré : {parent.name}",
                    message=(
                        f"Le lot {batch.lot_number or 'N/A'} de « {parent.name} » "
                        f"a expiré le {batch.date_expiry.isoformat()}."
                    ),
                    level="critical",
                    priority="high",
                    category="expire",
                    source=str(parent.id),
                    alert_key=_make_key(parent.team_id, f"batch_expire", batch.id),
                    source_type="inventory",
                )
                created += 1
            elif batch.date_expiry <= near_expiry_limit:
                days_left = (batch.date_expiry - today).days
                await _upsert_alert(
                    db,
                    team_id=parent.team_id,
                    title=f"Lot proche péremption : {parent.name}",
                    message=(
                        f"Le lot {batch.lot_number or 'N/A'} de « {parent.name} » "
                        f"expire dans {days_left} jour(s) ({batch.date_expiry.isoformat()})."
                    ),
                    level="warning",
                    priority="medium",
                    category="peremption",
                    source=str(parent.id),
                    alert_key=_make_key(parent.team_id, "batch_peremption", batch.id),
                    source_type="inventory",
                )
                created += 1
    except Exception as e:
        logger.warning("Batch expiry check failed: %s", e)

    return created


# ── Check: Orders ─────────────────────────────────────────────────────────────

async def _check_orders(db: AsyncSession) -> None:
    from app.models.order import Order

    today = date.today()
    result = await db.execute(
        select(Order).where(
            and_(
                Order.status.notin_(["Reçue", "Annulée"]),
                Order.delivery_date.isnot(None),
            )
        )
    )
    orders: list[Order] = list(result.scalars().all())

    created = 0
    for order in orders:
        if order.delivery_date and order.delivery_date < today:
            overdue_days = (today - order.delivery_date).days
            await _upsert_alert(
                db,
                team_id=order.team_id,
                title=f"Commande en retard : {order.product_name or 'article'}",
                message=(
                    f"La commande « {order.product_name or 'N/A'} » "
                    f"({order.supplier or 'fournisseur inconnu'}) est en retard de "
                    f"{overdue_days} jour(s). Date de livraison prévue : {order.delivery_date.isoformat()}."
                ),
                level="warning",
                priority="medium",
                category="commande_retard",
                source=str(order.id),
                alert_key=_make_key(order.team_id, "commande_retard", order.id),
                source_type="order",
            )
            created += 1

    return created


# ── Check: Animals ────────────────────────────────────────────────────────────

async def _check_animals(db: AsyncSession) -> int:
    from app.models.animal import Animal

    today = date.today()
    weaning_cutoff = today - timedelta(days=21)

    result = await db.execute(
        select(Animal).where(
            and_(
                Animal.status == "Vivant",
                Animal.birth_date.isnot(None),
                Animal.birth_date <= weaning_cutoff,
                Animal.tracking_status.in_(["Nouveau-né", "À sevrer"]),
            )
        )
    )
    animals_to_wean: list[Animal] = list(result.scalars().all())

    created = 0
    for animal in animals_to_wean:
        age_days = (today - animal.birth_date).days  # type: ignore[operator]
        label = animal.animal_id or animal.tmp_id or str(animal.id)[:8]
        await _upsert_alert(
            db,
            team_id=animal.team_id,
            title=f"Sevrage requis : {label}",
            message=(
                f"L'animal {label} ({animal.species}, cage {animal.cage or 'N/A'}) "
                f"a {age_days} jours et doit être sevré."
            ),
            level="warning",
            priority="medium",
            category="sevrage",
            source=str(animal.id),
            alert_key=_make_key(animal.team_id, "sevrage", animal.id),
            source_type="animal",
        )
        created += 1

    return created


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_key(team_id: uuid.UUID, category: str, entity_id: uuid.UUID) -> str:
    raw = f"{team_id}:{category}:{entity_id}"
    return hashlib.sha256(raw.encode()).hexdigest()[:64]


async def _upsert_alert(
    db: AsyncSession,
    *,
    team_id: uuid.UUID,
    title: str,
    message: str,
    level: str,
    priority: str,
    category: str,
    source: str,
    alert_key: str,
    source_type: str | None = None,
) -> None:
    """Create a new auto-alert or update the message of an existing open one."""
    from app.models.alert import Alert

    result = await db.execute(
        select(Alert).where(
            and_(
                Alert.team_id == team_id,
                Alert.alert_key == alert_key,
                Alert.resolved.is_(False),
            )
        )
    )
    existing = result.scalar_one_or_none()

    if existing:
        existing.message = message
        existing.title = title
        db.add(existing)
    else:
        alert = Alert(
            team_id=team_id,
            title=title,
            message=message,
            level=level,
            priority=priority,
            category=category,
            source=source,
            source_type=source_type,
            type="auto",
            alert_key=alert_key,
            destinations=[],
            mentions=[],
            resolved=False,
        )
        db.add(alert)
