import uuid
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q, Sum


class StockLocation(models.Model):
    code = models.SlugField(max_length=32, unique=True)
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class StockItem(models.Model):
    location = models.ForeignKey(
        StockLocation,
        on_delete=models.PROTECT,
        related_name="stock_items",
    )
    code = models.CharField(max_length=64)
    name = models.CharField(max_length=200)
    base_unit = models.CharField(max_length=16)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="stock_items_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name", "code"]
        constraints = [
            models.UniqueConstraint(
                fields=["location", "code"],
                name="inventory_stockitem_location_code_uniq",
            ),
            models.CheckConstraint(
                condition=~Q(code=""),
                name="inventory_stockitem_code_not_empty",
            ),
            models.CheckConstraint(
                condition=~Q(name=""),
                name="inventory_stockitem_name_not_empty",
            ),
            models.CheckConstraint(
                condition=~Q(base_unit=""),
                name="inventory_stockitem_unit_not_empty",
            ),
        ]
        permissions = [
            ("record_initial_stock", "Can record manager-verified opening stock"),
        ]

    @property
    def quantity_on_hand(self):
        total = self.movements.aggregate(total=Sum("quantity_delta"))["total"]
        return total if total is not None else Decimal("0")

    def __str__(self):
        return f"{self.name} ({self.code})"


class StockMovement(models.Model):
    class MovementType(models.TextChoices):
        OPENING = "opening", "Opening stock"
        DELIVERY = "delivery", "Delivery"
        SALE = "sale", "Sale or consumption"
        RETURN = "return", "Eligible return"
        WASTAGE = "wastage", "Wastage"
        BREAKAGE = "breakage", "Breakage"
        ADJUSTMENT = "adjustment", "Approved adjustment"
        COMPLIMENTARY = "complimentary", "Complimentary item"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    stock_item = models.ForeignKey(
        StockItem,
        on_delete=models.PROTECT,
        related_name="movements",
    )
    movement_type = models.CharField(max_length=20, choices=MovementType.choices)
    quantity_delta = models.DecimalField(max_digits=14, decimal_places=3)
    unit_cost = models.DecimalField(
        max_digits=14,
        decimal_places=4,
        null=True,
        blank=True,
    )
    reason = models.TextField()
    source_type = models.CharField(max_length=40)
    source_id = models.UUIDField(unique=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="stock_movements_recorded",
    )
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="stock_movements_verified",
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["stock_item"],
                condition=Q(movement_type="opening"),
                name="inventory_stockmovement_one_opening_per_item",
            ),
            models.CheckConstraint(
                condition=Q(
                    movement_type__in=[
                        "opening",
                        "delivery",
                        "sale",
                        "return",
                        "wastage",
                        "breakage",
                        "adjustment",
                        "complimentary",
                    ]
                ),
                name="inventory_stockmovement_type_valid",
            ),
            models.CheckConstraint(
                condition=~Q(quantity_delta=0),
                name="inventory_stockmovement_nonzero_qty",
            ),
            models.CheckConstraint(
                condition=Q(unit_cost__isnull=True) | Q(unit_cost__gte=0),
                name="inventory_stockmovement_cost_nonnegative",
            ),
            models.CheckConstraint(
                condition=(
                    ~Q(movement_type="opening")
                    | (
                        Q(quantity_delta__gt=0)
                        & Q(unit_cost__isnull=False)
                        & Q(verified_by__isnull=False)
                        & Q(verified_at__isnull=False)
                    )
                ),
                name="inventory_opening_stock_verified",
            ),
            models.CheckConstraint(
                condition=~Q(reason=""),
                name="inventory_stockmovement_reason_not_empty",
            ),
            models.CheckConstraint(
                condition=~Q(source_type=""),
                name="inventory_stockmovement_source_type_not_empty",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise RuntimeError("Stock movements are immutable.")
        if self.movement_type == self.MovementType.OPENING:
            if not (self.verified_by_id and self.verified_at):
                raise ValidationError("Opening stock must be verified by a manager.")
            if not self.verified_by.has_perm("inventory.record_initial_stock"):
                raise ValidationError(
                    "Opening stock must be verified by an authorised manager."
                )
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("Stock movements are immutable.")
