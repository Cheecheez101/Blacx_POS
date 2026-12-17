from django.contrib.auth.models import Group, Permission
from django.db.models.signals import post_migrate
from django.dispatch import receiver


@receiver(post_migrate)
def configure_catalog_permissions(sender, **kwargs):
    if sender.label != "catalog":
        return

    catalog_permissions = list(
        Permission.objects.filter(content_type__app_label="catalog")
    )
    management_permissions = [
        permission
        for permission in catalog_permissions
        if permission.codename.startswith(("view_", "add_", "change_"))
    ]
    view_permissions = [
        permission
        for permission in catalog_permissions
        if permission.codename.startswith("view_")
    ]
    for role_name in ("Owner", "Manager"):
        group, _ = Group.objects.get_or_create(name=role_name)
        group.permissions.add(*management_permissions)
    for role_name in ("Bartender", "Waiter"):
        group, _ = Group.objects.get_or_create(name=role_name)
        group.permissions.add(*view_permissions)
