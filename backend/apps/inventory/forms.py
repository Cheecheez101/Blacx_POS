import uuid

from django import forms

from .models import StockItem


class StockItemForm(forms.ModelForm):
    class Meta:
        model = StockItem
        fields = ["location", "code", "name", "base_unit"]

    def clean_code(self):
        return self.cleaned_data["code"].strip()

    def clean_name(self):
        return self.cleaned_data["name"].strip()

    def clean_base_unit(self):
        return self.cleaned_data["base_unit"].strip()


class OpeningStockForm(forms.Form):
    source_id = forms.UUIDField(
        initial=uuid.uuid4,
        widget=forms.HiddenInput,
    )
    quantity = forms.DecimalField(max_digits=14, decimal_places=3, min_value=0)
    unit_cost = forms.DecimalField(max_digits=14, decimal_places=4, min_value=0)
    reason = forms.CharField(widget=forms.Textarea, max_length=2000)

    def clean_quantity(self):
        quantity = self.cleaned_data["quantity"]
        if quantity == 0:
            raise forms.ValidationError("Opening quantity must be greater than zero.")
        return quantity

    def clean_reason(self):
        reason = self.cleaned_data["reason"].strip()
        if not reason:
            raise forms.ValidationError("A reason is required.")
        return reason
