from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    failed_login_attempts = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(blank=True, null=True)
    must_change_password = models.BooleanField(default=False)

    def is_login_locked(self):
        return bool(self.locked_until and self.locked_until > timezone.now())


class AccountAuditEvent(models.Model):
    EVENT_LOGIN_SUCCESS = "login.success"
    EVENT_LOGIN_FAILED = "login.failed"
    EVENT_LOGOUT = "logout"
    EVENT_ACCOUNT_CREATED = "account.created"
    EVENT_ACCOUNT_MODIFIED = "account.modified"
    EVENT_ACCOUNT_ACTIVATED = "account.activated"
    EVENT_ACCOUNT_DEACTIVATED = "account.deactivated"
    EVENT_PERMISSION_CHANGED = "permission.changed"
    EVENT_PASSWORD_CHANGED = "password.changed"
    EVENT_OWNER_BOOTSTRAPPED = "owner.bootstrapped"
    EVENT_CATALOG_CATEGORY_CREATED = "catalog.category.created"
    EVENT_CATALOG_CATEGORY_MODIFIED = "catalog.category.modified"
    EVENT_CATALOG_CATEGORY_DEACTIVATED = "catalog.category.deactivated"
    EVENT_CATALOG_PRODUCT_CREATED = "catalog.product.created"
    EVENT_CATALOG_PRODUCT_MODIFIED = "catalog.product.modified"
    EVENT_CATALOG_PRODUCT_DEACTIVATED = "catalog.product.deactivated"
    EVENT_CATALOG_OPTION_CREATED = "catalog.option.created"
    EVENT_CATALOG_OPTION_MODIFIED = "catalog.option.modified"
    EVENT_CATALOG_OPTION_DEACTIVATED = "catalog.option.deactivated"
    EVENT_CATALOG_PRICE_RECORDED = "catalog.price.recorded"

    event_type = models.CharField(max_length=64)
    actor = models.ForeignKey(
        "accounts.User",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="account_audit_events",
    )
    target_user = models.ForeignKey(
        "accounts.User",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="targeted_account_audit_events",
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["event_type", "created_at"]),
            models.Index(fields=["target_user", "created_at"]),
        ]

    def save(self, *args, **kwargs):
        if self.pk:
            raise RuntimeError("Account audit events are immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("Account audit events are immutable.")
