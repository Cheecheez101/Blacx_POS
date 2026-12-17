from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import AccountAuditEvent
from apps.catalog.models import (
    Product,
    ProductCategory,
    ProductSellingOption,
    SellingPriceHistory,
)
from apps.catalog.forms import ProductForm


User = get_user_model()
STRONG_PASSWORD = "Bar!staff-access-483920"


class CatalogueFoundationTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="catalog-owner",
            password=STRONG_PASSWORD,
        )
        self.owner.groups.add(Group.objects.get(name="Owner"))
        self.manager = User.objects.create_user(
            username="catalog-manager",
            password=STRONG_PASSWORD,
        )
        self.manager.groups.add(Group.objects.get(name="Manager"))
        self.bartender = User.objects.create_user(
            username="catalog-bartender",
            password=STRONG_PASSWORD,
        )
        self.bartender.groups.add(Group.objects.get(name="Bartender"))
        self.waiter = User.objects.create_user(
            username="catalog-waiter",
            password=STRONG_PASSWORD,
        )
        self.waiter.groups.add(Group.objects.get(name="Waiter"))

    def create_category(self, code="DRINKS", name="Drinks"):
        category, _ = ProductCategory.objects.get_or_create(
            code=code,
            defaults={
                "name": name,
                "is_active": True,
                "created_by": self.manager,
                "modified_by": self.manager,
            },
        )
        return category

    def create_product(self, code="BEER-001", name="Test Beer"):
        category = self.create_category()
        return Product.objects.create(
            category=category,
            code=code,
            name=name,
            description="",
            is_active=True,
            is_stock_tracked=True,
            created_by=self.manager,
            modified_by=self.manager,
        )

    def create_option(self, product=None, code="FULL"):
        product = product or self.create_product()
        return ProductSellingOption.objects.create(
            product=product,
            code=code,
            name="Full",
            quantity=Decimal("1.000"),
            quantity_unit="bottle",
            is_active=True,
            created_by=self.manager,
            modified_by=self.manager,
        )

    def test_category_creation_records_audit_and_preserves_status(self):
        self.client.force_login(self.manager)

        response = self.client.post(
            reverse("catalog:category-create"),
            {"code": "BEER", "name": "Beer", "is_active": "on"},
        )

        self.assertRedirects(response, reverse("catalog:category-list"))
        category = ProductCategory.objects.get(code="BEER")
        self.assertTrue(category.is_active)
        self.assertTrue(
            AccountAuditEvent.objects.filter(
                event_type=AccountAuditEvent.EVENT_CATALOG_CATEGORY_CREATED,
                actor=self.manager,
                metadata__category_id=category.pk,
            ).exists()
        )

    def test_category_and_product_names_and_codes_are_unique(self):
        self.create_category()
        with transaction.atomic(), self.assertRaises(IntegrityError):
            ProductCategory.objects.create(
                code="DRINKS",
                name="Drinks",
                created_by=self.manager,
                modified_by=self.manager,
            )
        product = self.create_product()
        with transaction.atomic(), self.assertRaises(IntegrityError):
            Product.objects.create(
                category=product.category,
                code=product.code,
                name="Duplicate code",
                created_by=self.manager,
                modified_by=self.manager,
            )

    def test_product_edit_keeps_current_inactive_category_but_create_excludes_it(self):
        active_category = self.create_category(code="ACTIVE", name="Active")
        inactive_category = self.create_category(code="INACTIVE", name="Inactive")
        inactive_category.is_active = False
        inactive_category.save(update_fields=["is_active", "updated_at"])
        product = Product.objects.create(
            category=inactive_category,
            code="OLD-CAT",
            name="Existing Product",
            created_by=self.manager,
            modified_by=self.manager,
        )

        edit_form = ProductForm(instance=product)
        create_form = ProductForm()
        edit_category_ids = set(edit_form.fields["category"].queryset.values_list("pk", flat=True))
        create_category_ids = set(create_form.fields["category"].queryset.values_list("pk", flat=True))

        self.assertIn(inactive_category.pk, edit_category_ids)
        self.assertIn(active_category.pk, edit_category_ids)
        self.assertIn(active_category.pk, create_category_ids)
        self.assertNotIn(inactive_category.pk, create_category_ids)

    def test_category_deactivation_preserves_referencing_products(self):
        product = self.create_product()
        category = product.category
        self.client.force_login(self.manager)

        response = self.client.post(
            reverse("catalog:category-deactivate", args=[category.pk])
        )

        self.assertRedirects(response, reverse("catalog:category-list"))
        category.refresh_from_db()
        product.refresh_from_db()
        self.assertFalse(category.is_active)
        self.assertEqual(product.category, category)
        self.assertTrue(
            AccountAuditEvent.objects.filter(
                event_type=AccountAuditEvent.EVENT_CATALOG_CATEGORY_DEACTIVATED,
                actor=self.manager,
                metadata__category_id=category.pk,
            ).exists()
        )

    def test_product_creation_edit_and_deactivation_are_audited(self):
        category = self.create_category()
        self.client.force_login(self.owner)

        create_response = self.client.post(
            reverse("catalog:product-create"),
            {
                "category": str(category.pk),
                "code": "GIN-750",
                "name": "Gin 750 ml",
                "description": "Test",
                "is_active": "on",
                "is_stock_tracked": "on",
            },
        )
        product = Product.objects.get(code="GIN-750")
        self.assertRedirects(
            create_response,
            reverse("catalog:product-detail", args=[product.pk]),
        )

        edit_response = self.client.post(
            reverse("catalog:product-update", args=[product.pk]),
            {
                "category": str(category.pk),
                "code": "GIN-750",
                "name": "Updated Gin",
                "description": "Updated",
                "is_active": "on",
                "is_stock_tracked": "on",
            },
        )
        self.assertRedirects(
            edit_response,
            reverse("catalog:product-detail", args=[product.pk]),
        )

        deactivate_response = self.client.post(
            reverse("catalog:product-deactivate", args=[product.pk])
        )
        self.assertRedirects(
            deactivate_response,
            reverse("catalog:product-detail", args=[product.pk]),
        )
        product.refresh_from_db()
        self.assertFalse(product.is_active)
        self.assertTrue(
            AccountAuditEvent.objects.filter(
                event_type=AccountAuditEvent.EVENT_CATALOG_PRODUCT_DEACTIVATED,
                actor=self.owner,
                metadata__product_id=product.pk,
            ).exists()
        )

    def test_selling_option_requires_positive_decimal_quantity(self):
        product = self.create_product()
        option = self.create_option(product=product)
        self.assertEqual(option.quantity, Decimal("1.000"))

        with transaction.atomic(), self.assertRaises(IntegrityError):
            ProductSellingOption.objects.create(
                product=product,
                code="ZERO",
                name="Zero",
                quantity=Decimal("0.000"),
                quantity_unit="bottle",
                created_by=self.manager,
                modified_by=self.manager,
            )

    def test_selling_option_code_is_unique_per_product(self):
        product = self.create_product()
        self.create_option(product=product, code="FULL")
        with transaction.atomic(), self.assertRaises(IntegrityError):
            ProductSellingOption.objects.create(
                product=product,
                code="FULL",
                name="Duplicate",
                quantity=Decimal("1.000"),
                quantity_unit="bottle",
                created_by=self.manager,
                modified_by=self.manager,
            )

    def test_price_history_preserves_previous_and_is_immutable(self):
        option = self.create_option()
        effective = timezone.now()
        first = SellingPriceHistory.objects.create(
            selling_option=option,
            unit_price=Decimal("300.00"),
            effective_at=effective,
            actor=self.manager,
        )
        second = SellingPriceHistory.objects.create(
            selling_option=option,
            unit_price=Decimal("350.00"),
            effective_at=effective + timezone.timedelta(minutes=1),
            previous_unit_price=first.unit_price,
            actor=self.manager,
        )

        self.assertEqual(second.previous_unit_price, Decimal("300.00"))
        second.unit_price = Decimal("400.00")
        with self.assertRaisesRegex(RuntimeError, "immutable"):
            second.save()
        with self.assertRaisesRegex(RuntimeError, "immutable"):
            second.delete()
        first.refresh_from_db()
        self.assertEqual(first.unit_price, Decimal("300.00"))

    def test_manager_can_record_price_and_audit(self):
        option = self.create_option()
        self.client.force_login(self.manager)

        response = self.client.post(
            reverse(
                "catalog:price-create",
                args=[option.product.pk, option.pk],
            ),
            {
                "unit_price": "300.00",
                "effective_at": timezone.now().isoformat(),
                "reason": "Approved catalogue price",
            },
        )

        self.assertRedirects(
            response,
            reverse("catalog:product-detail", args=[option.product.pk]),
        )
        price = SellingPriceHistory.objects.get(selling_option=option)
        self.assertEqual(price.unit_price, Decimal("300.00"))
        self.assertTrue(
            AccountAuditEvent.objects.filter(
                event_type=AccountAuditEvent.EVENT_CATALOG_PRICE_RECORDED,
                actor=self.manager,
                metadata__option_id=option.pk,
            ).exists()
        )

    def test_future_price_is_not_current_or_previous(self):
        option = self.create_option()
        current = SellingPriceHistory.objects.create(
            selling_option=option,
            unit_price=Decimal("300.00"),
            effective_at=timezone.now(),
            actor=self.manager,
        )
        future = SellingPriceHistory.objects.create(
            selling_option=option,
            unit_price=Decimal("400.00"),
            effective_at=timezone.now() + timezone.timedelta(days=1),
            previous_unit_price=current.unit_price,
            actor=self.manager,
        )

        self.assertEqual(option.current_unit_price, Decimal("300.00"))
        self.assertEqual(future.previous_unit_price, Decimal("300.00"))

    def test_duplicate_effective_date_price_is_rejected_by_database(self):
        option = self.create_option()
        effective = timezone.now()
        SellingPriceHistory.objects.create(
            selling_option=option,
            unit_price=Decimal("300.00"),
            effective_at=effective,
            actor=self.manager,
        )

        with transaction.atomic(), self.assertRaises(IntegrityError):
            SellingPriceHistory.objects.create(
                selling_option=option,
                unit_price=Decimal("350.00"),
                effective_at=effective,
                actor=self.manager,
            )

    def test_owner_manager_access_bartender_waiter_view_only(self):
        self.create_category()
        self.create_product()
        self.assertTrue(self.owner.has_perm("catalog.add_product"))
        self.assertTrue(self.manager.has_perm("catalog.change_product"))
        self.assertTrue(self.bartender.has_perm("catalog.view_product"))
        self.assertTrue(self.waiter.has_perm("catalog.view_product"))
        self.assertFalse(self.bartender.has_perm("catalog.add_product"))
        self.assertFalse(self.waiter.has_perm("catalog.change_product"))
        self.assertFalse(self.owner.has_perm("catalog.delete_product"))
        self.assertFalse(self.manager.has_perm("catalog.delete_productcategory"))

    def test_bartender_cannot_create_category_or_product(self):
        self.client.force_login(self.bartender)

        category_response = self.client.get(reverse("catalog:category-create"))
        product_response = self.client.get(reverse("catalog:product-create"))

        self.assertEqual(category_response.status_code, 403)
        self.assertEqual(product_response.status_code, 403)

    def test_bartender_and_waiter_can_view_catalogue_pages(self):
        self.create_category()
        self.create_product()

        self.client.force_login(self.bartender)
        bartender_response = self.client.get(reverse("catalog:product-list"))
        self.assertEqual(bartender_response.status_code, 200)

        self.client.force_login(self.waiter)
        waiter_response = self.client.get(reverse("catalog:product-list"))
        self.assertEqual(waiter_response.status_code, 200)
