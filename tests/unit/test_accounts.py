from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command, CommandError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import AccountAuditEvent
from apps.employees.models import Employee


User = get_user_model()
STRONG_PASSWORD = "Bar!staff-access-483920"


class AuthenticationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="bartender",
            password=STRONG_PASSWORD,
        )
        self.user.groups.add(Group.objects.get(name="Bartender"))

    def test_successful_login_records_audit_and_uses_internal_home(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "bartender", "password": STRONG_PASSWORD},
        )

        self.assertRedirects(response, reverse("accounts:home"))
        self.assertTrue(self.user.check_password(STRONG_PASSWORD))
        self.assertEqual(
            AccountAuditEvent.objects.filter(
                event_type=AccountAuditEvent.EVENT_LOGIN_SUCCESS,
                target_user=self.user,
            ).count(),
            1,
        )

    def test_login_rejects_external_next_url(self):
        response = self.client.post(
            f"{reverse('accounts:login')}?next=https://example.com",
            {"username": "bartender", "password": STRONG_PASSWORD},
        )

        self.assertRedirects(response, reverse("accounts:home"))

    def test_failed_attempts_lock_account(self):
        for _ in range(5):
            self.client.post(
                reverse("accounts:login"),
                {"username": "bartender", "password": "incorrect"},
            )

        self.user.refresh_from_db()
        self.assertEqual(self.user.failed_login_attempts, 5)
        self.assertGreater(self.user.locked_until, timezone.now())

        response = self.client.post(
            reverse("accounts:login"),
            {"username": "bartender", "password": STRONG_PASSWORD},
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertEqual(
            AccountAuditEvent.objects.filter(
                event_type=AccountAuditEvent.EVENT_LOGIN_FAILED,
                target_user=self.user,
                metadata__reason="locked_account",
            ).count(),
            1,
        )

    def test_inactive_account_cannot_log_in(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])

        response = self.client.post(
            reverse("accounts:login"),
            {"username": "bartender", "password": STRONG_PASSWORD},
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.user.refresh_from_db()
        self.assertEqual(self.user.failed_login_attempts, 0)
        self.assertTrue(
            AccountAuditEvent.objects.filter(
                event_type=AccountAuditEvent.EVENT_LOGIN_FAILED,
                target_user=self.user,
                metadata__reason="inactive_account",
            ).exists()
        )

    def test_logout_requires_post_and_is_audited(self):
        self.client.force_login(self.user)

        self.assertEqual(self.client.get(reverse("accounts:logout")).status_code, 405)
        response = self.client.post(reverse("accounts:logout"))

        self.assertRedirects(response, reverse("accounts:login"))
        self.assertTrue(
            AccountAuditEvent.objects.filter(
                event_type=AccountAuditEvent.EVENT_LOGOUT,
                actor=self.user,
            ).exists()
        )

    def test_password_change_keeps_session_and_records_audit(self):
        self.client.force_login(self.user)
        new_password = "Updated!password-4952"

        response = self.client.post(
            reverse("accounts:password-change"),
            {
                "old_password": STRONG_PASSWORD,
                "new_password1": new_password,
                "new_password2": new_password,
            },
        )

        self.assertRedirects(response, reverse("accounts:password-change-done"))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(new_password))
        self.assertIn("_auth_user_id", self.client.session)
        self.assertTrue(
            AccountAuditEvent.objects.filter(
                event_type=AccountAuditEvent.EVENT_PASSWORD_CHANGED,
                actor=self.user,
            ).exists()
        )

    def test_required_password_change_is_enforced_and_cleared(self):
        self.user.must_change_password = True
        self.user.save(update_fields=["must_change_password"])
        self.client.force_login(self.user)

        response = self.client.get(reverse("accounts:home"))
        self.assertRedirects(response, reverse("accounts:password-change"))

        new_password = "Changed!owner-password-29384"
        response = self.client.post(
            reverse("accounts:password-change"),
            {
                "old_password": STRONG_PASSWORD,
                "new_password1": new_password,
                "new_password2": new_password,
            },
        )

        self.assertRedirects(response, reverse("accounts:password-change-done"))
        self.user.refresh_from_db()
        self.assertFalse(self.user.must_change_password)
        self.assertTrue(self.user.check_password(new_password))
        self.assertEqual(self.client.get(reverse("accounts:home")).status_code, 200)


class OwnerBootstrapTests(TestCase):
    def test_bootstrap_creates_non_superuser_owner_with_forced_change_and_audit(self):
        password = "J8!vQx2#rP6@mL4z"
        output = StringIO()
        with patch(
            "builtins.input",
            side_effect=[
                "change-ticket-482",
                "initial-owner",
                "Initial Owner",
                "+254700000000",
                "owner@example.test",
            ],
        ), patch("getpass.getpass", side_effect=[password, password]), patch(
            "apps.accounts.management.commands.bootstrap_owner._has_interactive_terminal",
            return_value=True,
        ):
            call_command("bootstrap_owner", stdout=output)

        owner = User.objects.get(username="initial-owner")
        self.assertFalse(owner.is_superuser)
        self.assertFalse(owner.is_staff)
        self.assertTrue(owner.must_change_password)
        self.assertTrue(owner.check_password(password))
        self.assertTrue(owner.has_perm("employees.manage_employee_permissions"))
        self.assertEqual(owner.employee.full_name, "Initial Owner")
        audit_event = AccountAuditEvent.objects.get(
            event_type=AccountAuditEvent.EVENT_OWNER_BOOTSTRAPPED,
            target_user=owner,
        )
        self.assertIsNone(audit_event.actor)
        self.assertEqual(
            audit_event.metadata["operator_reference"],
            "change-ticket-482",
        )
        self.assertNotIn(password, output.getvalue())

    def test_bootstrap_refuses_to_create_a_second_owner_before_prompting(self):
        existing_owner = User.objects.create_user(
            username="existing-owner",
            password=STRONG_PASSWORD,
        )
        existing_owner.groups.add(Group.objects.get(name="Owner"))

        with patch("builtins.input") as prompt:
            with self.assertRaises(CommandError):
                call_command("bootstrap_owner", stdout=StringIO())

        prompt.assert_not_called()
        self.assertEqual(User.objects.filter(groups__name="Owner").count(), 1)

    def test_bootstrap_refuses_noninteractive_password_input(self):
        with patch(
            "apps.accounts.management.commands.bootstrap_owner._has_interactive_terminal",
            return_value=False,
        ), patch("builtins.input") as prompt:
            with self.assertRaises(CommandError):
                call_command("bootstrap_owner", stdout=StringIO())

        prompt.assert_not_called()


class EmployeeManagementTests(TestCase):
    def setUp(self):
        self.manager = User.objects.create_user(
            username="manager",
            password=STRONG_PASSWORD,
        )
        self.manager.groups.add(Group.objects.get(name="Manager"))
        self.owner = User.objects.create_user(
            username="owner",
            password=STRONG_PASSWORD,
        )
        self.owner.groups.add(Group.objects.get(name="Owner"))
        self.bartender = User.objects.create_user(
            username="bartender",
            password=STRONG_PASSWORD,
        )
        self.bartender.groups.add(Group.objects.get(name="Bartender"))

    def test_role_permissions_do_not_make_all_staff_managers(self):
        self.assertTrue(self.owner.has_perm("employees.manage_employee_permissions"))
        self.assertFalse(self.manager.has_perm("employees.manage_employee_permissions"))
        self.assertTrue(self.manager.has_perm("employees.add_employee"))
        self.assertFalse(self.bartender.has_perm("employees.view_employee"))

    def test_manager_can_create_non_admin_employee_with_audit(self):
        self.client.force_login(self.manager)

        response = self.client.post(
            reverse("employees:create"),
            {
                "full_name": "Amina Baraka",
                "phone": "+254700000000",
                "username": "amina",
                "password": STRONG_PASSWORD,
                "confirm_password": STRONG_PASSWORD,
                "email": "amina@example.test",
                "role": "Bartender",
                "is_active": "on",
            },
        )

        self.assertRedirects(response, reverse("employees:list"))
        employee = Employee.objects.get(user__username="amina")
        self.assertEqual(employee.created_by, self.manager)
        self.assertEqual(employee.modified_by, self.manager)
        self.assertEqual(list(employee.user.groups.values_list("name", flat=True)), ["Bartender"])
        self.assertTrue(
            AccountAuditEvent.objects.filter(
                event_type=AccountAuditEvent.EVENT_ACCOUNT_CREATED,
                actor=self.manager,
                target_user=employee.user,
            ).exists()
        )

    def test_manager_cannot_assign_administrative_role(self):
        self.client.force_login(self.manager)

        response = self.client.post(
            reverse("employees:create"),
            {
                "full_name": "New Manager",
                "username": "newmanager",
                "password": STRONG_PASSWORD,
                "confirm_password": STRONG_PASSWORD,
                "role": "Manager",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="newmanager").exists())

    def test_manager_cannot_modify_owner_account(self):
        Employee.objects.create(
            user=self.owner,
            full_name="Owner",
            created_by=self.owner,
            modified_by=self.owner,
        )
        self.client.force_login(self.manager)

        response = self.client.get(
            reverse("employees:update", args=[self.owner.employee.pk])
        )

        self.assertEqual(response.status_code, 403)

    def test_owner_role_and_activation_changes_are_audited(self):
        staff_user = User.objects.create_user(
            username="staff",
            password=STRONG_PASSWORD,
        )
        staff_user.groups.add(Group.objects.get(name="Bartender"))
        employee = Employee.objects.create(
            user=staff_user,
            full_name="Staff Member",
            created_by=self.owner,
            modified_by=self.owner,
        )
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("employees:update", args=[employee.pk]),
            {
                "full_name": "Staff Member Updated",
                "phone": "+254700000000",
                "username": "staff",
                "email": "",
                "role": "Waiter",
            },
        )

        self.assertRedirects(response, reverse("employees:list"))
        employee.refresh_from_db()
        staff_user.refresh_from_db()
        self.assertEqual(employee.full_name, "Staff Member Updated")
        self.assertEqual(employee.modified_by, self.owner)
        self.assertFalse(staff_user.is_active)
        self.assertEqual(list(staff_user.groups.values_list("name", flat=True)), ["Waiter"])
        self.assertTrue(
            AccountAuditEvent.objects.filter(
                event_type=AccountAuditEvent.EVENT_ACCOUNT_DEACTIVATED,
                actor=self.owner,
                target_user=staff_user,
            ).exists()
        )
        modification = AccountAuditEvent.objects.get(
            event_type=AccountAuditEvent.EVENT_ACCOUNT_MODIFIED,
            actor=self.owner,
            target_user=staff_user,
        )
        self.assertEqual(
            modification.metadata["changes"]["full_name"],
            {"old": "Staff Member", "new": "Staff Member Updated"},
        )
        self.assertTrue(
            AccountAuditEvent.objects.filter(
                event_type=AccountAuditEvent.EVENT_PERMISSION_CHANGED,
                actor=self.owner,
                target_user=staff_user,
                metadata__old_role="Bartender",
                metadata__new_role="Waiter",
            ).exists()
        )

    def test_bartender_cannot_access_employee_management(self):
        self.client.force_login(self.bartender)

        self.assertEqual(
            self.client.get(reverse("employees:list")).status_code,
            403,
        )

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(reverse("employees:list"))

        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={reverse('employees:list')}",
        )

