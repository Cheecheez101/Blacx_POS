from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class ProductCategory(models.Model):
    code = models.CharField(max_length=32, unique=True)
    name = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="catalog_categories_created",
    )
    modified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="catalog_categories_modified",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "code"]
        constraints = [
            models.UniqueConstraint(
                fields=["name"],
                name="catalog_category_name_uniq",
            ),
            models.CheckConstraint(
                condition=~models.Q(code=""),
                name="catalog_category_code_not_empty",
            ),
            models.CheckConstraint(
                condition=~models.Q(name=""),
                name="catalog_category_name_not_empty",
            ),
        ]

    def __str__(self):
        return self.name


class Product(models.Model):
    category = models.ForeignKey(
        ProductCategory,
        on_delete=models.PROTECT,
        related_name="products",
    )
    code = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    is_stock_tracked = models.BooleanField(
        default=True,
        help_text="No StockItem foreign key is created in this catalogue foundation.",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="catalog_products_created",
    )
    modified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="catalog_products_modified",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "code"]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(code=""),
                name="catalog_product_code_not_empty",
            ),
            models.CheckConstraint(
                condition=~models.Q(name=""),
                name="catalog_product_name_not_empty",
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.code})"


class ProductSellingOption(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="selling_options",
    )
    code = models.CharField(max_length=32)
    name = models.CharField(max_length=100)
    quantity = models.DecimalField(
        max_digits=14,
        decimal_places=3,
        help_text="Configured consumption quantity. Final stock-unit mapping is pending owner approval.",
    )
    quantity_unit = models.CharField(
        max_length=32,
        blank=True,
        help_text="Human-readable unit label. Base-unit conversion rules remain pending owner approval.",
    )
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="catalog_selling_options_created",
    )
    modified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="catalog_selling_options_modified",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["product__name", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["product", "code"],
                name="catalog_selling_option_product_code_uniq",
            ),
            models.CheckConstraint(
                condition=~models.Q(code=""),
                name="catalog_selling_option_code_not_empty",
            ),
            models.CheckConstraint(
                condition=~models.Q(name=""),
                name="catalog_selling_option_name_not_empty",
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name="catalog_selling_option_quantity_positive",
            ),
        ]

    def __str__(self):
        unit = f" {self.quantity_unit}" if self.quantity_unit else ""
        return f"{self.product.name} - {self.name} ({self.quantity}{unit})"

    @property
    def current_unit_price(self):
        price = (
            self.price_history.filter(effective_at__lte=timezone.now())
            .order_by("-effective_at", "-created_at")
            .first()
        )
        return price.unit_price if price is not None else None


class SellingPriceHistory(models.Model):
    selling_option = models.ForeignKey(
        ProductSellingOption,
        on_delete=models.PROTECT,
        related_name="price_history",
    )
    unit_price = models.DecimalField(max_digits=14, decimal_places=2)
    effective_at = models.DateTimeField(default=timezone.now)
    previous_unit_price = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
    )
    reason = models.TextField(blank=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="catalog_prices_recorded",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-effective_at", "-created_at"]
        indexes = [
            models.Index(
                fields=["selling_option", "-effective_at"],
                name="catalog_price_option_eff_idx",
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["selling_option", "effective_at"],
                name="catalog_price_option_effective_uniq",
            ),
            models.CheckConstraint(
                condition=models.Q(unit_price__gte=0),
                name="catalog_selling_price_nonnegative",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise RuntimeError("Selling-price history is immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("Selling-price history is immutable.")
