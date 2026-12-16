import sys
from getpass import getpass

from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, connection, transaction

from apps.accounts.models import AccountAuditEvent, User
from apps.employees.models import Employee


class Command(BaseCommand):
    help = "Create the first Owner account and require a password change at first login."

    def handle(self, *args, **options):
        owner_group = self._get_owner_group()
        self._ensure_no_owner(owner_group)
        if not _has_interactive_terminal():
            raise CommandError(
                "Owner bootstrap requires an interactive terminal for a non-echoing password prompt."
            )

        operator_reference = input("Authorized operator reference for audit: ").strip()
        username = input("Owner username: ").strip()
        full_name = input("Owner full name: ").strip()
        phone = input("Owner phone (optional): ").strip()
        email = input("Owner email (optional): ").strip()
        password = getpass("Initial Owner password: ")
        password_confirmation = getpass("Confirm initial Owner password: ")

        if not operator_reference or not username or not full_name:
            raise CommandError(
                "Operator reference, username, and full name are required."
            )
        if password != password_confirmation:
            raise CommandError("The password entries do not match.")

        user = User(
            username=username,
            email=email,
            is_active=True,
            is_staff=False,
            is_superuser=False,
            must_change_password=True,
        )
        employee = Employee(
            full_name=full_name,
            phone=phone,
        )
        try:
            user.full_clean(exclude=["password"])
            employee.full_clean(
                exclude=[
                    "user",
                    "created_at",
                    "updated_at",
                    "created_by",
                    "modified_by",
                ]
            )
            validate_password(password, user=user)
        except ValidationError as error:
            raise CommandError("; ".join(error.messages)) from error

        try:
            with transaction.atomic():
                if connection.vendor == "postgresql":
                    with connection.cursor() as cursor:
                        cursor.execute(
                            "SELECT pg_advisory_xact_lock("
                            "hashtextextended(%s, 0))",
                            ["blacx_pos.bootstrap_owner"],
                        )
                    owner_group = Group.objects.get(pk=owner_group.pk)
                else:
                    owner_group = Group.objects.select_for_update().get(
                        pk=owner_group.pk
                    )
                self._ensure_no_owner(owner_group)
                if not owner_group.permissions.filter(
                    content_type__app_label="employees",
                    codename="manage_employee_permissions",
                ).exists():
                    raise CommandError(
                        "Owner permissions are missing; review and apply migrations first."
                    )

                user.set_password(password)
                user.save()
                employee.user = user
                employee.save()
                user.groups.add(owner_group)
                AccountAuditEvent.objects.create(
                    event_type=AccountAuditEvent.EVENT_OWNER_BOOTSTRAPPED,
                    target_user=user,
                    metadata={
                        "bootstrap_method": "manage.py bootstrap_owner",
                        "operator_reference": operator_reference,
                        "must_change_password": True,
                    },
                )
        except Group.DoesNotExist as error:
            raise CommandError(
                "The Owner role is unavailable; apply and verify migrations first."
            ) from error
        except IntegrityError as error:
            raise CommandError(
                "Owner bootstrap failed because of a database constraint; no account was created."
            ) from error

        self.stdout.write(
            self.style.SUCCESS(
                "The initial Owner account and employee profile were created. "
                "A password change is required at first login."
            )
        )

    @staticmethod
    def _get_owner_group():
        try:
            return Group.objects.get(name="Owner")
        except Group.DoesNotExist as error:
            raise CommandError(
                "The Owner role is unavailable; apply and verify migrations first."
            ) from error

    @staticmethod
    def _ensure_no_owner(owner_group):
        if User.objects.filter(groups=owner_group).exists():
            raise CommandError(
                "An Owner account already exists; bootstrap is one-time and cannot be repeated."
            )


def _has_interactive_terminal():
    return sys.stdin.isatty() and sys.stderr.isatty()
