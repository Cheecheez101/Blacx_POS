from django import forms
from django.utils import timezone

from .models import (
    Product,
    ProductCategory,
    ProductSellingOption,
    SellingPriceHistory,
)


class ProductCategoryForm(forms.ModelForm):
    class Meta:
        model = ProductCategory
        fields = ["code", "name", "is_active"]

    def clean_code(self):
        code = self.cleaned_data["code"].strip()
        if not code:
            raise forms.ValidationError("A category code is required.")
        return code

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if not name:
            raise forms.ValidationError("A category name is required.")
        return name


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            "category",
            "code",
            "name",
            "description",
            "is_active",
            "is_stock_tracked",
        ]

    def clean_code(self):
        code = self.cleaned_data["code"].strip()
        if not code:
            raise forms.ValidationError("A product code is required.")
        return code

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if not name:
            raise forms.ValidationError("A product name is required.")
        return name

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        active_categories = ProductCategory.objects.filter(is_active=True)
        if self.instance and self.instance.pk and self.instance.category_id:
            self.fields["category"].queryset = (
                active_categories | ProductCategory.objects.filter(
                    pk=self.instance.category_id
                )
            ).distinct()
        else:
            self.fields["category"].queryset = active_categories


class ProductSellingOptionForm(forms.ModelForm):
    class Meta:
        model = ProductSellingOption
        fields = ["code", "name", "quantity", "quantity_unit", "is_active"]

    def clean_code(self):
        code = self.cleaned_data["code"].strip()
        if not code:
            raise forms.ValidationError("A selling-option code is required.")
        return code

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if not name:
            raise forms.ValidationError("A selling-option name is required.")
        return name

    def clean_quantity(self):
        quantity = self.cleaned_data["quantity"]
        if quantity <= 0:
            raise forms.ValidationError("Quantity must be greater than zero.")
        return quantity

    def clean_quantity_unit(self):
        return self.cleaned_data["quantity_unit"].strip()


class SellingPriceHistoryForm(forms.ModelForm):
    class Meta:
        model = SellingPriceHistory
        fields = ["unit_price", "effective_at", "reason"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["effective_at"].initial = timezone.now()

    def clean_unit_price(self):
        price = self.cleaned_data["unit_price"]
        if price < 0:
            raise forms.ValidationError("Selling price cannot be negative.")
        return price
