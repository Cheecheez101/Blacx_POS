import uuid
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier
from unittest import skipUnless
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser, Group
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import (
    IntegrityError,
    close_old_connections,
    connection,
    transaction,
)
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import AccountAuditEvent
from apps.inventory.models import StockItem, StockLocation, StockMovement
from apps.inventory.services import (
    InitialStockAlreadyRecorded,
    StockMovementConflict,
    record_initial_stock,
)


User = get_user_model()
STRONG_PASSWORD = "Bar!staff-access-483920"


class InventoryFoundationTests(TestCase):
    def setUp(self):
        manager_group = Group.objects.get(name="Manager")
        bartender_group = Group.objects.get(name="Bartender")
        owner_group = Group.objects.get(name="Owner")
        waiter_group = Group.objects.get(name="Waiter")
        self.manager = User.objects.create_user(
            username="inventory-manager",
            password=STRONG_PASSWORD,
        )
        self.manager.groups.add(manager_group)
        self.bartender = User.objects.create_user(
            username="inventory-bartender",
            password=STRONG_PASSWORD,
        )
        self.bartender.groups.add(bartender_group)
        self.owner = User.objects.create_user(
            username="inventory-owner",
            password=STRONG_PASSWORD,
        )
        self.owner.groups.add(owner_group)
        self.waiter = User.objects.create_user(
            username="inventory-waiter",
            password=STRONG_PASSWORD,
        )
        self.waiter.groups.add(waiter_group)
        self.location, _ = StockLocation.objects.get_or_create(
            code="bar",
            defaults={"name": "Bar"},
        )

    def create_stock_item(self, code="BEER-001"):
        return StockItem.objects.create(
            location=self.location,
            code=code,
            name="Bottled beer",
            base_unit="each",
            created_by=self.manager,
        )

    def test_inventory_permissions_are_limited_to_owner_and_manager(self):
        for user in (self.owner, self.manager):
            with self.subTest(role=user.username):
                self.assertTrue(user.has_perm("inventory.view_stockitem"))
                self.assertTrue(user.has_perm("inventory.add_stockitem"))
                self.assertTrue(user.has_perm("inventory.record_initial_stock"))
                self.assertTrue(user.has_perm("inventory.view_stockmovement"))
        for user in (self.bartender, self.waiter):
            with self.subTest(role=user.username):
                self.assertFalse(user.has_perm("inventory.view_stockitem"))
                self.assertFalse(user.has_perm("inventory.add_stockitem"))
                self.assertFalse(user.has_perm("inventory.record_initial_stock"))
                self.assertFalse(user.has_perm("inventory.view_stockmovement"))

    def test_manager_can_create_stock_item_with_audit_event(self):
        self.client.force_login(self.manager)

        response = self.client.post(
            reverse("inventory:stock-item-create"),
            {
                "location": self.location.pk,
                "code": "GIN-001",
                "name": "Gin",
                "base_unit": "ml",
            },
        )

        self.assertRedirects(response, reverse("inventory:stock-items"))
        item = StockItem.objects.get(code="GIN-001")
        self.assertEqual(item.location, self.location)
        self.assertEqual(item.created_by, self.manager)
        self.assertTrue(
            AccountAuditEvent.objects.filter(
                event_type="inventory.stock_item_created",
                actor=self.manager,
                metadata__stock_item_id=item.pk,
            ).exists()
        )

    def test_stock_item_and_audit_event_roll_back_together_on_audit_failure(self):
        self.client.force_login(self.manager)

        with patch(
            "apps.inventory.views.AccountAuditEvent.objects.create",
            side_effect=RuntimeError("injected audit failure"),
        ):
            with self.assertRaisesRegex(RuntimeError, "injected audit failure"):
                self.client.post(
                    reverse("inventory:stock-item-create"),
                    {
                        "location": self.location.pk,
                        "code": "ATOMIC-001",
                        "name": "Atomic test item",
                        "base_unit": "each",
                    },
                )

        self.assertFalse(StockItem.objects.filter(code="ATOMIC-001").exists())
        self.assertFalse(
            AccountAuditEvent.objects.filter(
                event_type="inventory.stock_item_created",
                actor=self.manager,
            ).exists()
        )

    def test_manager_can_assign_stock_item_to_an_existing_location(self):
        test_location = StockLocation.objects.create(
            code="test-stockroom",
            name="Test stockroom",
        )
        self.client.force_login(self.manager)

        response = self.client.post(
            reverse("inventory:stock-item-create"),
            {
                "location": test_location.pk,
                "code": "TEST-001",
                "name": "Test item",
                "base_unit": "each",
            },
        )

        self.assertRedirects(response, reverse("inventory:stock-items"))
        item = StockItem.objects.get(code="TEST-001")
        self.assertEqual(item.location, test_location)
        self.assertTrue(
            AccountAuditEvent.objects.filter(
                event_type="inventory.stock_item_created",
                actor=self.manager,
                metadata__location_id=test_location.pk,
            ).exists()
        )

    def test_manager_cannot_assign_stock_item_to_an_unknown_location(self):
        self.client.force_login(self.manager)

        response = self.client.post(
            reverse("inventory:stock-item-create"),
            {
                "location": 999999,
                "code": "INVALID-001",
                "name": "Invalid item",
                "base_unit": "each",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(StockItem.objects.filter(code="INVALID-001").exists())

    def test_bartender_cannot_access_inventory_ui(self):
        self.client.force_login(self.bartender)

        response = self.client.get(reverse("inventory:stock-items"))

        self.assertEqual(response.status_code, 403)

    def test_waiter_cannot_access_inventory_ui_and_anonymous_user_is_redirected(self):
        response = self.client.get(reverse("inventory:stock-items"))
        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={reverse('inventory:stock-items')}",
        )

        self.client.force_login(self.waiter)
        self.assertEqual(
            self.client.get(reverse("inventory:stock-items")).status_code,
            403,
        )

    def test_owner_and_manager_can_access_inventory_ui(self):
        for user in (self.owner, self.manager):
            self.client.force_login(user)
            with self.subTest(role=user.username):
                response = self.client.get(reverse("inventory:stock-items"))
                self.assertEqual(response.status_code, 200)

    def test_opening_stock_is_verified_audited_and_idempotent(self):
        item = self.create_stock_item()
        source_id = uuid.uuid4()

        movement = record_initial_stock(
            stock_item=item,
            quantity=Decimal("24.000"),
            unit_cost=Decimal("175.2500"),
            reason="Counted and verified at opening.",
            actor=self.manager,
            source_id=source_id,
        )
        retry = record_initial_stock(
            stock_item=item,
            quantity=Decimal("24.000"),
            unit_cost=Decimal("175.2500"),
            reason="Counted and verified at opening.",
            actor=self.manager,
            source_id=source_id,
        )

        self.assertEqual(retry.pk, movement.pk)
        self.assertEqual(item.quantity_on_hand, Decimal("24.000"))
        self.assertEqual(movement.actor, self.manager)
        self.assertEqual(movement.verified_by, self.manager)
        self.assertIsNotNone(movement.verified_at)
        self.assertEqual(StockMovement.objects.filter(stock_item=item).count(), 1)
        self.assertEqual(
            AccountAuditEvent.objects.filter(
                event_type="inventory.opening_stock_verified",
                actor=self.manager,
            ).count(),
            1,
        )

    def test_opening_stock_form_replay_is_idempotent(self):
        item = self.create_stock_item()
        self.client.force_login(self.manager)
        url = reverse("inventory:opening-stock-create", args=[item.pk])
        form_response = self.client.get(url)
        source_id = form_response.context["form"]["source_id"].value()
        payload = {
            "source_id": source_id,
            "quantity": "3.000",
            "unit_cost": "1.0000",
            "reason": "Verified.",
        }

        first_response = self.client.post(url, payload)
        retry_response = self.client.post(url, payload)

        self.assertRedirects(first_response, reverse("inventory:stock-items"))
        self.assertRedirects(retry_response, reverse("inventory:stock-items"))
        self.assertEqual(
            StockMovement.objects.filter(
                stock_item=item,
                movement_type=StockMovement.MovementType.OPENING,
            ).count(),
            1,
        )
        self.assertEqual(
            AccountAuditEvent.objects.filter(
                event_type="inventory.opening_stock_verified"
            ).count(),
            1,
        )

    def test_idempotent_replay_by_another_manager_preserves_original_actor_and_verifier(self):
        item = self.create_stock_item()
        second_manager = User.objects.create_user(
            username="inventory-manager-replay",
            password=STRONG_PASSWORD,
        )
        second_manager.groups.add(Group.objects.get(name="Manager"))
        source_id = uuid.uuid4()

        original = record_initial_stock(
            stock_item=item,
            quantity=Decimal("3.000"),
            unit_cost=Decimal("1.0000"),
            reason="Verified.",
            actor=self.manager,
            source_id=source_id,
        )
        replay = record_initial_stock(
            stock_item=item,
            quantity=Decimal("3.000"),
            unit_cost=Decimal("1.0000"),
            reason="Verified.",
            actor=second_manager,
            source_id=source_id,
        )

        self.assertEqual(replay.pk, original.pk)
        self.assertEqual(replay.actor_id, self.manager.pk)
        self.assertEqual(replay.verified_by_id, self.manager.pk)
        self.assertEqual(
            AccountAuditEvent.objects.filter(
                event_type="inventory.opening_stock_verified"
            ).count(),
            1,
        )

    def test_opening_stock_rechecks_authorization_on_matching_replay(self):
        item = self.create_stock_item()
        source_id = uuid.uuid4()
        record_initial_stock(
            stock_item=item,
            quantity=Decimal("3.000"),
            unit_cost=Decimal("1.0000"),
            reason="Verified.",
            actor=self.manager,
            source_id=source_id,
        )

        with self.assertRaises(PermissionDenied):
            record_initial_stock(
                stock_item=item,
                quantity=Decimal("3.000"),
                unit_cost=Decimal("1.0000"),
                reason="Verified.",
                actor=self.bartender,
                source_id=source_id,
            )

    def test_source_id_replay_rejects_different_item_quantity_cost_or_reason(self):
        first_item = self.create_stock_item()
        second_item = self.create_stock_item(code="BEER-002")
        cases = [
            (second_item, Decimal("3.000"), Decimal("1.0000"), "Verified."),
            (first_item, Decimal("4.000"), Decimal("1.0000"), "Verified."),
            (first_item, Decimal("3.000"), Decimal("2.0000"), "Verified."),
            (first_item, Decimal("3.000"), Decimal("1.0000"), "Other reason."),
        ]
        source_id = uuid.uuid4()
        record_initial_stock(
            stock_item=first_item,
            quantity=Decimal("3.000"),
            unit_cost=Decimal("1.0000"),
            reason="Verified.",
            actor=self.manager,
            source_id=source_id,
        )

        for stock_item, quantity, unit_cost, reason in cases:
            with self.subTest(
                item=stock_item.pk,
                quantity=quantity,
                unit_cost=unit_cost,
                reason=reason,
            ):
                with self.assertRaises(StockMovementConflict):
                    record_initial_stock(
                        stock_item=stock_item,
                        quantity=quantity,
                        unit_cost=unit_cost,
                        reason=reason,
                        actor=self.manager,
                        source_id=source_id,
                    )

    def test_source_id_replay_rejects_existing_non_opening_movement(self):
        item = self.create_stock_item()
        source_id = uuid.uuid4()
        StockMovement.objects.create(
            stock_item=item,
            movement_type=StockMovement.MovementType.DELIVERY,
            quantity_delta=Decimal("3.000"),
            unit_cost=Decimal("1.0000"),
            reason="Delivery.",
            source_type="delivery",
            source_id=source_id,
            actor=self.manager,
        )

        with self.assertRaises(StockMovementConflict):
            record_initial_stock(
                stock_item=item,
                quantity=Decimal("3.000"),
                unit_cost=Decimal("1.0000"),
                reason="Delivery.",
                actor=self.manager,
                source_id=source_id,
            )

    def test_opening_movement_and_audit_event_roll_back_together_on_audit_failure(self):
        item = self.create_stock_item()

        with patch(
            "apps.inventory.services.AccountAuditEvent.objects.create",
            side_effect=RuntimeError("injected audit failure"),
        ):
            with self.assertRaisesRegex(RuntimeError, "injected audit failure"):
                record_initial_stock(
                    stock_item=item,
                    quantity=Decimal("3.000"),
                    unit_cost=Decimal("1.0000"),
                    reason="Verified.",
                    actor=self.manager,
                    source_id=uuid.uuid4(),
                )

        self.assertFalse(StockMovement.objects.filter(stock_item=item).exists())
        self.assertFalse(
            AccountAuditEvent.objects.filter(
                event_type="inventory.opening_stock_verified"
            ).exists()
        )

    def test_movement_failure_does_not_create_audit_event(self):
        item = self.create_stock_item()
        with patch(
            "apps.inventory.services.StockMovement.objects.create",
            side_effect=RuntimeError("injected movement failure"),
        ) as movement_create, patch(
            "apps.inventory.services.AccountAuditEvent.objects.create"
        ) as audit_create:
            with self.assertRaisesRegex(RuntimeError, "injected movement failure"):
                record_initial_stock(
                    stock_item=item,
                    quantity=Decimal("3.000"),
                    unit_cost=Decimal("1.0000"),
                    reason="Verified.",
                    actor=self.manager,
                    source_id=uuid.uuid4(),
                )

        movement_create.assert_called_once()
        audit_create.assert_not_called()
        self.assertFalse(StockMovement.objects.filter(stock_item=item).exists())
        self.assertFalse(
            AccountAuditEvent.objects.filter(
                event_type="inventory.opening_stock_verified"
            ).exists()
        )

    def test_opening_stock_requires_manager_permission_and_decimal_values(self):
        item = self.create_stock_item()

        for actor in (self.bartender, self.waiter, AnonymousUser()):
            with self.subTest(actor=actor):
                with self.assertRaises(PermissionDenied):
                    record_initial_stock(
                        stock_item=item,
                        quantity=Decimal("3.000"),
                        unit_cost=Decimal("1.0000"),
                        reason="Verified.",
                        actor=actor,
                        source_id=uuid.uuid4(),
                    )

        with self.assertRaises(TypeError):
            record_initial_stock(
                stock_item=item,
                quantity=3.0,
                unit_cost=Decimal("1.0000"),
                reason="Verified.",
                actor=self.manager,
                source_id=uuid.uuid4(),
            )

    def test_opening_stock_rejects_conflicting_replay_and_second_opening(self):
        item = self.create_stock_item()
        source_id = uuid.uuid4()
        record_initial_stock(
            stock_item=item,
            quantity=Decimal("3.000"),
            unit_cost=Decimal("1.0000"),
            reason="Verified.",
            actor=self.manager,
            source_id=source_id,
        )

        with self.assertRaises(StockMovementConflict):
            record_initial_stock(
                stock_item=item,
                quantity=Decimal("4.000"),
                unit_cost=Decimal("1.0000"),
                reason="Different payload.",
                actor=self.manager,
                source_id=source_id,
            )

        with self.assertRaises(InitialStockAlreadyRecorded):
            record_initial_stock(
                stock_item=item,
                quantity=Decimal("4.000"),
                unit_cost=Decimal("1.0000"),
                reason="Second opening.",
                actor=self.manager,
                source_id=uuid.uuid4(),
            )
        self.assertEqual(item.quantity_on_hand, Decimal("3.000"))

    def test_stock_movement_cannot_be_updated_or_deleted(self):
        item = self.create_stock_item()
        movement = record_initial_stock(
            stock_item=item,
            quantity=Decimal("3.000"),
            unit_cost=Decimal("1.0000"),
            reason="Verified.",
            actor=self.manager,
            source_id=uuid.uuid4(),
        )

        movement.reason = "Changed."
        with self.assertRaisesRegex(RuntimeError, "immutable"):
            movement.save()
        with self.assertRaisesRegex(RuntimeError, "immutable"):
            movement.delete()

    def test_opening_movement_rejects_non_manager_verifier(self):
        item = self.create_stock_item()
        movement = StockMovement(
            stock_item=item,
            movement_type=StockMovement.MovementType.OPENING,
            quantity_delta=Decimal("3.000"),
            unit_cost=Decimal("1.0000"),
            reason="Verified.",
            source_type="opening",
            source_id=uuid.uuid4(),
            actor=self.bartender,
            verified_by=self.bartender,
            verified_at=timezone.now(),
        )

        with self.assertRaisesRegex(ValidationError, "authorised manager"):
            movement.save()

    def test_database_constraints_reject_invalid_opening_and_movement_values(self):
        item = self.create_stock_item()
        valid = {
            "stock_item": item,
            "movement_type": StockMovement.MovementType.OPENING,
            "quantity_delta": Decimal("3.000"),
            "unit_cost": Decimal("1.0000"),
            "reason": "Verified.",
            "source_type": "opening",
            "source_id": uuid.uuid4(),
            "actor": self.manager,
            "verified_by": self.manager,
            "verified_at": timezone.now(),
        }
        invalid_movements = [
            {**valid, "verified_by": None, "source_id": uuid.uuid4()},
            {**valid, "verified_at": None, "source_id": uuid.uuid4()},
            {**valid, "unit_cost": None, "source_id": uuid.uuid4()},
            {**valid, "quantity_delta": Decimal("0.000"), "source_id": uuid.uuid4()},
            {**valid, "movement_type": "unknown", "source_id": uuid.uuid4()},
        ]

        for movement_fields in invalid_movements:
            with self.subTest(movement_fields=movement_fields):
                with self.assertRaises(IntegrityError):
                    with transaction.atomic():
                        StockMovement.objects.bulk_create(
                            [StockMovement(**movement_fields)]
                        )


class InventoryPostgreSQLTests(TestCase):
    @skipUnless(connection.vendor == "postgresql", "PostgreSQL-specific verification")
    def test_migrations_constraints_sequences_and_runtime_role_privileges(self):
        from django.conf import settings
        from django.db.migrations.recorder import MigrationRecorder

        database = connection.settings_dict["NAME"]
        test_database = settings.POSTGRES_TEST_DB
        runtime_user = "blacx_pos_app"
        test_user = connection.settings_dict["USER"]
        self.assertEqual(database, test_database)
        self.assertNotEqual(database, "blacx_pos")
        self.assertNotEqual(test_user, runtime_user)
        self.assertNotEqual(test_user, "blacx_pos_migration")
        self.assertEqual(test_user, "blacx_pos_test_runner")

        applied = MigrationRecorder(connection).applied_migrations()
        self.assertIn(("inventory", "0001_initial"), applied)
        self.assertIn(
            (
                "inventory",
                "0002_stockmovement_inventory_stockmovement_one_opening_per_item",
            ),
            applied,
        )

        with connection.cursor() as cursor:
            constraints = connection.introspection.get_constraints(
                cursor,
                "inventory_stockmovement",
            )
            self.assertTrue(
                {
                    "inventory_stockmovement_one_opening_per_item",
                    "inventory_stockmovement_type_valid",
                    "inventory_stockmovement_nonzero_qty",
                    "inventory_opening_stock_verified",
                }.issubset(constraints.keys()),
                f"Unexpected inventory constraints: {sorted(constraints)}",
            )

            cursor.execute(
                """
                SELECT c.relname
                FROM pg_catalog.pg_class c
                WHERE c.relkind = 'S'
                  AND c.relname IN (
                      'inventory_stocklocation_id_seq',
                      'inventory_stockitem_id_seq'
                  )
                """
            )
            sequences = {row[0] for row in cursor.fetchall()}
            self.assertIn("inventory_stocklocation_id_seq", sequences)
            self.assertIn("inventory_stockitem_id_seq", sequences)

            cursor.execute(
                """
                SELECT r.oid
                FROM pg_catalog.pg_roles r
                WHERE r.rolname = 'blacx_pos_app'
                """
            )
            runtime_role = cursor.fetchone()
            self.assertIsNotNone(runtime_role, "blacx_pos_app role is unavailable")
            cursor.execute(
                """
                SELECT r.oid
                FROM pg_catalog.pg_roles r
                WHERE r.rolname = 'blacx_pos_migration'
                """
            )
            migration_role = cursor.fetchone()
            self.assertIsNotNone(
                migration_role,
                "blacx_pos_migration role is unavailable",
            )
            cursor.execute(
                "SELECT pg_catalog.pg_has_role(%s, %s, 'MEMBER')",
                [runtime_role[0], migration_role[0]],
            )
            self.assertFalse(
                cursor.fetchone()[0],
                "Runtime role must not inherit migration-role privileges",
            )

            cursor.execute(
                """
                SELECT t.relname,
                       t.relowner = %s AS runtime_is_owner,
                       pg_catalog.has_table_privilege(%s, t.oid, 'INSERT'),
                       pg_catalog.has_table_privilege(%s, t.oid, 'UPDATE'),
                       pg_catalog.has_table_privilege(%s, t.oid, 'DELETE'),
                       pg_catalog.has_table_privilege(%s, t.oid, 'TRUNCATE')
                FROM pg_catalog.pg_class t
                WHERE t.relname IN (
                      'inventory_stocklocation',
                      'inventory_stockitem',
                      'inventory_stockmovement',
                      'accounts_accountauditevent'
                  )
                  AND t.relkind IN ('r', 'p')
                """,
                [
                    runtime_role[0],
                    runtime_user,
                    runtime_user,
                    runtime_user,
                    runtime_user,
                ],
            )
            table_privileges = cursor.fetchall()
            self.assertEqual(len(table_privileges), 4)
            allowed_insert_tables = {
                "inventory_stockitem",
                "inventory_stockmovement",
                "accounts_accountauditevent",
            }
            for (
                table,
                is_owner,
                can_insert,
                can_update,
                can_delete,
                can_truncate,
            ) in table_privileges:
                with self.subTest(table=table):
                    self.assertFalse(is_owner)
                    self.assertFalse(can_update)
                    self.assertFalse(can_delete)
                    self.assertFalse(can_truncate)
                    if can_insert:
                        self.assertIn(table, allowed_insert_tables)

            cursor.execute(
                """
                SELECT c.relname,
                       pg_catalog.has_sequence_privilege(%s, c.oid, 'USAGE'),
                       pg_catalog.has_sequence_privilege(%s, c.oid, 'SELECT'),
                       pg_catalog.has_sequence_privilege(%s, c.oid, 'UPDATE'),
                       pg_catalog.has_sequence_privilege(current_user, c.oid, 'USAGE'),
                       pg_catalog.has_sequence_privilege(current_user, c.oid, 'SELECT')
                FROM pg_catalog.pg_class c
                WHERE c.relname IN (
                      'inventory_stocklocation_id_seq',
                      'inventory_stockitem_id_seq'
                  )
                  AND c.relkind = 'S'
                """,
                [runtime_user, runtime_user, runtime_user],
            )
            sequence_privileges = cursor.fetchall()
            self.assertEqual(len(sequence_privileges), 2)
            for (
                sequence,
                app_usage,
                app_select,
                app_update,
                test_usage,
                test_select,
            ) in sequence_privileges:
                with self.subTest(sequence=sequence):
                    self.assertFalse(app_update)
                    self.assertTrue(test_usage)
                    self.assertTrue(test_select)


@skipUnless(
    connection.vendor == "postgresql",
    "Concurrent row-lock test requires PostgreSQL",
)
class InventoryOpeningStockConcurrencyTests(TransactionTestCase):
    reset_sequences = True
    serialized_rollback = True

    def setUp(self):
        manager_group = Group.objects.get(name="Manager")
        self.manager = User.objects.create_user(
            username="inventory-concurrent-manager",
            password=STRONG_PASSWORD,
        )
        self.manager.groups.add(manager_group)
        self.location, _ = StockLocation.objects.get_or_create(
            code="bar",
            defaults={"name": "Bar"},
        )
        self.item = StockItem.objects.create(
            location=self.location,
            code="CONCURRENT-001",
            name="Concurrent stock item",
            base_unit="each",
            created_by=self.manager,
        )

    def test_concurrent_matching_replays_commit_one_movement_and_audit(self):
        manager_id = self.manager.pk
        item_id = self.item.pk
        source_id = uuid.uuid4()
        barrier = Barrier(2)

        def replay():
            close_old_connections()
            try:
                actor = User.objects.get(pk=manager_id)
                stock_item = StockItem.objects.get(pk=item_id)
                barrier.wait(timeout=10)
                return record_initial_stock(
                    stock_item=stock_item,
                    quantity=Decimal("3.000"),
                    unit_cost=Decimal("1.0000"),
                    reason="Concurrent opening.",
                    actor=actor,
                    source_id=source_id,
                ).pk
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: replay(), range(2)))

        self.assertEqual(results[0], results[1])
        self.assertEqual(
            StockMovement.objects.filter(
                stock_item=self.item,
                movement_type=StockMovement.MovementType.OPENING,
            ).count(),
            1,
        )
        self.assertEqual(
            AccountAuditEvent.objects.filter(
                event_type="inventory.opening_stock_verified",
            ).count(),
            1,
        )
