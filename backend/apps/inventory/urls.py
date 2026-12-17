from django.urls import path

from .views import (
    opening_stock_create,
    stock_item_create,
    stock_item_list,
    stock_movement_list,
)


app_name = "inventory"

urlpatterns = [
    path("", stock_item_list, name="stock-items"),
    path("items/create/", stock_item_create, name="stock-item-create"),
    path(
        "items/<int:pk>/opening-stock/",
        opening_stock_create,
        name="opening-stock-create",
    ),
    path("items/<int:pk>/movements/", stock_movement_list, name="stock-movements"),
]
