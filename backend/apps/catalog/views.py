from django.contrib.auth.decorators import login_required, permission_required
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.models import AccountAuditEvent
from apps.accounts.views import record_audit

from .forms import (
    ProductCategoryForm,
    ProductForm,
    ProductSellingOptionForm,
    SellingPriceHistoryForm,
)
from .models import (
    Product,
    ProductCategory,
    ProductSellingOption,
    SellingPriceHistory,
)


def audit_catalog(request, event_type, metadata=None):
    record_audit(
        request,
        event_type,
        actor=request.user,
        metadata=metadata or {},
    )


@login_required
@permission_required(
    "catalog.view_productcategory",
    raise_exception=True,
)
def catalog_index(request):
    return render(
        request,
        "catalog/index.html",
        {
            "category_count": ProductCategory.objects.count(),
            "product_count": Product.objects.count(),
            "active_product_count": Product.objects.filter(is_active=True).count(),
        },
    )


@login_required
@permission_required("catalog.view_productcategory", raise_exception=True)
def category_list(request):
    categories = ProductCategory.objects.all()
    return render(
        request,
        "catalog/category_list.html",
        {"categories": categories},
    )


@login_required
@permission_required("catalog.add_productcategory", raise_exception=True)
def category_create(request):
    form = ProductCategoryForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            category = form.save(commit=False)
            category.created_by = request.user
            category.modified_by = request.user
            category.save()
            audit_catalog(
                request,
                AccountAuditEvent.EVENT_CATALOG_CATEGORY_CREATED,
                {"category_id": category.pk, "code": category.code, "name": category.name},
            )
        return redirect("catalog:category-list")
    return render(
        request,
        "catalog/category_form.html",
        {"form": form, "title": "Create category"},
    )


@login_required
@permission_required("catalog.change_productcategory", raise_exception=True)
def category_update(request, pk):
    category = get_object_or_404(ProductCategory, pk=pk)
    form = ProductCategoryForm(request.POST or None, instance=category)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            old_values = {
                "code": category.code,
                "name": category.name,
                "is_active": category.is_active,
            }
            category = form.save(commit=False)
            category.modified_by = request.user
            category.save()
            changes = {
                field: {"old": old_values[field], "new": getattr(category, field)}
                for field in old_values
                if old_values[field] != getattr(category, field)
            }
            audit_catalog(
                request,
                AccountAuditEvent.EVENT_CATALOG_CATEGORY_MODIFIED,
                {"category_id": category.pk, "changes": changes},
            )
        return redirect("catalog:category-list")
    return render(
        request,
        "catalog/category_form.html",
        {"form": form, "title": "Edit category", "category": category},
    )


@login_required
@permission_required("catalog.change_productcategory", raise_exception=True)
@require_POST
def category_deactivate(request, pk):
    category = get_object_or_404(ProductCategory, pk=pk)
    if not category.is_active:
        return redirect("catalog:category-list")
    with transaction.atomic():
        category.is_active = False
        category.modified_by = request.user
        category.save(update_fields=["is_active", "modified_by", "updated_at"])
        audit_catalog(
            request,
            AccountAuditEvent.EVENT_CATALOG_CATEGORY_DEACTIVATED,
            {"category_id": category.pk, "code": category.code},
        )
    return redirect("catalog:category-list")


@login_required
@permission_required("catalog.view_product", raise_exception=True)
def product_list(request):
    products = Product.objects.select_related("category").all()
    return render(request, "catalog/product_list.html", {"products": products})


@login_required
@permission_required("catalog.view_product", raise_exception=True)
def product_detail(request, pk):
    product = get_object_or_404(
        Product.objects.select_related("category"),
        pk=pk,
    )
    options = product.selling_options.all()
    return render(
        request,
        "catalog/product_detail.html",
        {"product": product, "options": options},
    )


@login_required
@permission_required("catalog.add_product", raise_exception=True)
def product_create(request):
    form = ProductForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            product = form.save(commit=False)
            product.created_by = request.user
            product.modified_by = request.user
            product.save()
            audit_catalog(
                request,
                AccountAuditEvent.EVENT_CATALOG_PRODUCT_CREATED,
                {
                    "product_id": product.pk,
                    "code": product.code,
                    "name": product.name,
                    "category_id": product.category_id,
                },
            )
        return redirect("catalog:product-detail", pk=product.pk)
    return render(
        request,
        "catalog/product_form.html",
        {"form": form, "title": "Create product"},
    )


@login_required
@permission_required("catalog.change_product", raise_exception=True)
def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, instance=product)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            old_values = {
                "category_id": product.category_id,
                "code": product.code,
                "name": product.name,
                "description": product.description,
                "is_active": product.is_active,
                "is_stock_tracked": product.is_stock_tracked,
            }
            product = form.save(commit=False)
            product.modified_by = request.user
            product.save()
            new_values = {
                "category_id": product.category_id,
                "code": product.code,
                "name": product.name,
                "description": product.description,
                "is_active": product.is_active,
                "is_stock_tracked": product.is_stock_tracked,
            }
            changes = {
                field: {"old": old_values[field], "new": new_values[field]}
                for field in old_values
                if old_values[field] != new_values[field]
            }
            audit_catalog(
                request,
                AccountAuditEvent.EVENT_CATALOG_PRODUCT_MODIFIED,
                {"product_id": product.pk, "changes": changes},
            )
        return redirect("catalog:product-detail", pk=product.pk)
    return render(
        request,
        "catalog/product_form.html",
        {"form": form, "title": "Edit product", "product": product},
    )


@login_required
@permission_required("catalog.change_product", raise_exception=True)
@require_POST
def product_deactivate(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if not product.is_active:
        return redirect("catalog:product-detail", pk=product.pk)
    with transaction.atomic():
        product.is_active = False
        product.modified_by = request.user
        product.save(update_fields=["is_active", "modified_by", "updated_at"])
        audit_catalog(
            request,
            AccountAuditEvent.EVENT_CATALOG_PRODUCT_DEACTIVATED,
            {"product_id": product.pk, "code": product.code},
        )
    return redirect("catalog:product-detail", pk=product.pk)


@login_required
@permission_required("catalog.add_productsellingoption", raise_exception=True)
def selling_option_create(request, product_pk):
    product = get_object_or_404(Product, pk=product_pk)
    form = ProductSellingOptionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            option = form.save(commit=False)
            option.product = product
            option.created_by = request.user
            option.modified_by = request.user
            option.save()
            audit_catalog(
                request,
                AccountAuditEvent.EVENT_CATALOG_OPTION_CREATED,
                {
                    "product_id": product.pk,
                    "option_id": option.pk,
                    "code": option.code,
                    "name": option.name,
                    "quantity": str(option.quantity),
                    "quantity_unit": option.quantity_unit,
                },
            )
        return redirect("catalog:product-detail", pk=product.pk)
    return render(
        request,
        "catalog/option_form.html",
        {"form": form, "product": product, "title": "Create selling option"},
    )


@login_required
@permission_required("catalog.change_productsellingoption", raise_exception=True)
def selling_option_update(request, product_pk, pk):
    product = get_object_or_404(Product, pk=product_pk)
    option = get_object_or_404(
        ProductSellingOption,
        pk=pk,
        product=product,
    )
    form = ProductSellingOptionForm(request.POST or None, instance=option)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            old_values = {
                "code": option.code,
                "name": option.name,
                "quantity": str(option.quantity),
                "quantity_unit": option.quantity_unit,
                "is_active": option.is_active,
            }
            option = form.save(commit=False)
            option.modified_by = request.user
            option.save()
            new_values = {
                "code": option.code,
                "name": option.name,
                "quantity": str(option.quantity),
                "quantity_unit": option.quantity_unit,
                "is_active": option.is_active,
            }
            audit_catalog(
                request,
                AccountAuditEvent.EVENT_CATALOG_OPTION_MODIFIED,
                {
                    "product_id": product.pk,
                    "option_id": option.pk,
                    "changes": {
                        field: {"old": old_values[field], "new": new_values[field]}
                        for field in old_values
                        if old_values[field] != new_values[field]
                    },
                },
            )
        return redirect("catalog:product-detail", pk=product.pk)
    return render(
        request,
        "catalog/option_form.html",
        {"form": form, "product": product, "title": "Edit selling option"},
    )


@login_required
@permission_required("catalog.change_productsellingoption", raise_exception=True)
@require_POST
def selling_option_deactivate(request, product_pk, pk):
    product = get_object_or_404(Product, pk=product_pk)
    option = get_object_or_404(ProductSellingOption, pk=pk, product=product)
    if not option.is_active:
        return redirect("catalog:product-detail", pk=product.pk)
    with transaction.atomic():
        option.is_active = False
        option.modified_by = request.user
        option.save(update_fields=["is_active", "modified_by", "updated_at"])
        audit_catalog(
            request,
            AccountAuditEvent.EVENT_CATALOG_OPTION_DEACTIVATED,
            {"product_id": product.pk, "option_id": option.pk, "code": option.code},
        )
    return redirect("catalog:product-detail", pk=product.pk)


@login_required
@permission_required("catalog.add_sellingpricehistory", raise_exception=True)
def selling_price_create(request, product_pk, option_pk):
    product = get_object_or_404(Product, pk=product_pk)
    option = get_object_or_404(
        ProductSellingOption,
        pk=option_pk,
        product=product,
    )
    form = SellingPriceHistoryForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                locked_option = ProductSellingOption.objects.select_for_update().get(
                    pk=option.pk
                )
                previous = (
                    SellingPriceHistory.objects.filter(selling_option=locked_option)
                    .filter(effective_at__lte=form.cleaned_data["effective_at"])
                    .order_by("-effective_at", "-created_at")
                    .first()
                )
                price = form.save(commit=False)
                price.selling_option = locked_option
                price.previous_unit_price = (
                    previous.unit_price if previous is not None else None
                )
                price.actor = request.user
                price.save()
                audit_catalog(
                    request,
                    AccountAuditEvent.EVENT_CATALOG_PRICE_RECORDED,
                    {
                        "product_id": product.pk,
                        "option_id": option.pk,
                        "price_id": price.pk,
                        "previous_unit_price": str(price.previous_unit_price)
                        if price.previous_unit_price is not None
                        else None,
                        "unit_price": str(price.unit_price),
                        "effective_at": price.effective_at.isoformat(),
                        "reason": price.reason,
                    },
                )
        except IntegrityError:
            form.add_error(
                "effective_at",
                "A selling-price version already exists at this effective time.",
            )
        else:
            return redirect("catalog:product-detail", pk=product.pk)
    return render(
        request,
        "catalog/price_form.html",
        {"form": form, "product": product, "option": option},
    )
