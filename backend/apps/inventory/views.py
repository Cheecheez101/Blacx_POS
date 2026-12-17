from django.contrib.auth.decorators import login_required, permission_required
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.models import AccountAuditEvent

from .forms import OpeningStockForm, StockItemForm
from .models import StockItem, StockLocation, StockMovement
from .services import (
    InitialStockAlreadyRecorded,
    StockMovementConflict,
    record_initial_stock,
)


@login_required
@permission_required("inventory.view_stockitem", raise_exception=True)
def stock_item_list(request):
    items = StockItem.objects.select_related("location").annotate(
        balance=Sum("movements__quantity_delta")
    )
    return render(request, "inventory/stock_item_list.html", {"items": items})


@login_required
@permission_required("inventory.add_stockitem", raise_exception=True)
def stock_item_create(request):
    form = StockItemForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            location = get_object_or_404(StockLocation, code="bar")
            item = form.save(commit=False)
            item.location = location
            item.created_by = request.user
            item.save()
            AccountAuditEvent.objects.create(
                event_type="inventory.stock_item_created",
                actor=request.user,
                metadata={
                    "stock_item_id": item.pk,
                    "location_id": item.location_id,
                    "code": item.code,
                    "name": item.name,
                    "base_unit": item.base_unit,
                },
            )
        return redirect("inventory:stock-items")
    return render(
        request,
        "inventory/stock_item_form.html",
        {"form": form, "title": "Create stock item"},
    )


@login_required
@permission_required("inventory.record_initial_stock", raise_exception=True)
def opening_stock_create(request, pk):
    item = get_object_or_404(StockItem, pk=pk)
    form = OpeningStockForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            record_initial_stock(
                stock_item=item,
                quantity=form.cleaned_data["quantity"],
                unit_cost=form.cleaned_data["unit_cost"],
                reason=form.cleaned_data["reason"],
                actor=request.user,
                source_id=form.cleaned_data["source_id"],
            )
        except InitialStockAlreadyRecorded as error:
            form.add_error(None, str(error))
        except StockMovementConflict as error:
            form.add_error(None, str(error))
        else:
            return redirect("inventory:stock-items")
    return render(
        request,
        "inventory/opening_stock_form.html",
        {"form": form, "item": item},
    )


@login_required
@permission_required("inventory.view_stockmovement", raise_exception=True)
def stock_movement_list(request, pk):
    item = get_object_or_404(StockItem, pk=pk)
    movements = StockMovement.objects.filter(stock_item=item).select_related(
        "actor", "verified_by"
    )
    return render(
        request,
        "inventory/stock_movement_list.html",
        {"item": item, "movements": movements},
    )
