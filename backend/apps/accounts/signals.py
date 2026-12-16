from django.apps import apps
from django.contrib.auth.models import Group, Permission
from django.db.models.signals import post_migrate
from django.dispatch import receiver


ROLES = ("Owner", "Manager", "Bartender", "Waiter")


@receiver(post_migrate)
def configure_role_groups(sender, **kwargs):
    if sender.label not in {"accounts", "employees"}:
        return

    groups = {name: Group.objects.get_or_create(name=name)[0] for name in ROLES}
    employee_permissions = list(
        Permission.objects.filter(content_type__app_label="employees")
    )
    owner_permissions = [
        permission
        for permission in employee_permissions
        if permission.codename
        in {
            "view_employee",
            "add_employee",
            "change_employee",
            "manage_employee_permissions",
        }
    ]
    manager_permissions = [
        permission
        for permission in employee_permissions
        if permission.codename in {"view_employee", "add_employee", "change_employee"}
    ]

    groups["Owner"].permissions.add(*owner_permissions)
    groups["Manager"].permissions.add(*manager_permissions)
