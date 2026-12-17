from django.urls import path

from .views import (
    catalog_index,
    category_create,
    category_deactivate,
    category_list,
    category_update,
    product_create,
    product_deactivate,
    product_detail,
    product_list,
    product_update,
    selling_option_create,
    selling_option_deactivate,
    selling_option_update,
    selling_price_create,
)


app_name = "catalog"

urlpatterns = [
    path("", catalog_index, name="index"),
    path("categories/", category_list, name="category-list"),
    path("categories/create/", category_create, name="category-create"),
    path("categories/<int:pk>/edit/", category_update, name="category-update"),
    path(
        "categories/<int:pk>/deactivate/",
        category_deactivate,
        name="category-deactivate",
    ),
    path("products/", product_list, name="product-list"),
    path("products/create/", product_create, name="product-create"),
    path("products/<int:pk>/", product_detail, name="product-detail"),
    path("products/<int:pk>/edit/", product_update, name="product-update"),
    path(
        "products/<int:pk>/deactivate/",
        product_deactivate,
        name="product-deactivate",
    ),
    path(
        "products/<int:product_pk>/options/create/",
        selling_option_create,
        name="option-create",
    ),
    path(
        "products/<int:product_pk>/options/<int:pk>/edit/",
        selling_option_update,
        name="option-update",
    ),
    path(
        "products/<int:product_pk>/options/<int:pk>/deactivate/",
        selling_option_deactivate,
        name="option-deactivate",
    ),
    path(
        "products/<int:product_pk>/options/<int:option_pk>/price/",
        selling_price_create,
        name="price-create",
    ),
]
