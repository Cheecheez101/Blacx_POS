from django.contrib.auth.models import Group, Permission
from django.db.models.signals import post_migrate
from django.dispatch import receiver


@receiver(post_migrate)
def configure_inventory_permissions(sender, **kwargs):
    if sender.label != "inventory":
        return

    permissions = list(
        Permission.objects.filter(
            content_type__app_label="inventory",
            codename__in={
                "view_stockitem",
                "add_stockitem",
                "record_initial_stock",
                "view_stockmovement",
            },
        )
    )
    for role_name in ("Owner", "Manager"):
        group, _ = Group.objects.get_or_create(name=role_name)
        group.permissions.add(*permissions)
