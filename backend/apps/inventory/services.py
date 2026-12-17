from decimal import Decimal

from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.accounts.models import AccountAuditEvent

from .models import StockItem, StockMovement


class StockMovementConflict(Exception):
    pass


class InitialStockAlreadyRecorded(Exception):
    pass


def _matches_opening(movement, stock_item, quantity, unit_cost, reason, actor):
    return (
        movement.stock_item_id == stock_item.pk
        and movement.movement_type == StockMovement.MovementType.OPENING
        and movement.quantity_delta == quantity
        and movement.unit_cost == unit_cost
        and movement.reason == reason
        and movement.actor_id == actor.pk
        and movement.verified_by_id == actor.pk
    )


def record_initial_stock(*, stock_item, quantity, unit_cost, reason, actor, source_id):
    if not actor.has_perm("inventory.record_initial_stock"):
        raise PermissionDenied("Only an authorised manager may verify opening stock.")
    if not isinstance(quantity, Decimal) or not isinstance(unit_cost, Decimal):
        raise TypeError("Stock quantities and costs must be Decimal values.")
    if quantity <= 0 or unit_cost < 0:
        raise ValueError("Opening quantity must be positive and unit cost non-negative.")
    reason = reason.strip()
    if not reason:
        raise ValueError("A reason is required for opening stock.")

    try:
        with transaction.atomic():
            locked_item = StockItem.objects.select_for_update().get(pk=stock_item.pk)
            existing = StockMovement.objects.filter(source_id=source_id).first()
            if existing:
                if _matches_opening(
                    existing, locked_item, quantity, unit_cost, reason, actor
                ):
                    return existing
                raise StockMovementConflict(
                    "This source ID was already used for a different stock movement."
                )

            if StockMovement.objects.filter(
                stock_item=locked_item,
                movement_type=StockMovement.MovementType.OPENING,
            ).exists():
                raise InitialStockAlreadyRecorded(
                    "Opening stock has already been recorded for this item."
                )

            movement = StockMovement.objects.create(
                stock_item=locked_item,
                movement_type=StockMovement.MovementType.OPENING,
                quantity_delta=quantity,
                unit_cost=unit_cost,
                reason=reason,
                source_type="opening",
                source_id=source_id,
                actor=actor,
                verified_by=actor,
                verified_at=timezone.now(),
            )
            AccountAuditEvent.objects.create(
                event_type="inventory.opening_stock_verified",
                actor=actor,
                metadata={
                    "movement_id": str(movement.pk),
                    "stock_item_id": locked_item.pk,
                    "location_id": locked_item.location_id,
                    "quantity": str(quantity),
                    "unit_cost": str(unit_cost),
                    "reason": reason,
                },
            )
            return movement
    except IntegrityError:
        existing = StockMovement.objects.filter(source_id=source_id).first()
        if existing and _matches_opening(
            existing, stock_item, quantity, unit_cost, reason, actor
        ):
            return existing
        if existing:
            raise StockMovementConflict(
                "This source ID was already used for a different stock movement."
            )
        if StockMovement.objects.filter(
            stock_item=stock_item,
            movement_type=StockMovement.MovementType.OPENING,
        ).exists():
            raise InitialStockAlreadyRecorded(
                "Opening stock has already been recorded for this item."
            )
        raise
