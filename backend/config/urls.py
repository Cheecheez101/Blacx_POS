from django.urls import include, path

from apps.core.views import health_check


urlpatterns = [
    path("health/", health_check, name="health-check"),
    path("accounts/", include("apps.accounts.urls")),
    path("inventory/", include("apps.inventory.urls")),
    path("catalog/", include("apps.catalog.urls")),
    path("", include("apps.employees.urls")),
]
