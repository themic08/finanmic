from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Project, FinancialItem, FinancialMovement

class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ["name", "description", "start_date", "end_date", "initial_balance", "members"]
        widgets = {"start_date": forms.DateInput(attrs={"type": "date"}), "end_date": forms.DateInput(attrs={"type": "date"}), "members": forms.SelectMultiple(attrs={"class": "form-select", "size": 5})}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user and not user.is_superuser:
            self.fields.pop("members")

class ItemForm(forms.ModelForm):
    class Meta:
        model = FinancialItem
        fields = ["project", "name", "kind", "planned_amount", "icon", "description"]
        widgets = {"planned_amount": forms.NumberInput(attrs={"step": "0.01", "min": "0"})}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user and not user.is_superuser:
            self.fields["project"].queryset = Project.objects.filter(members=user, is_active=True)
        self.fields["project"].queryset = self.fields["project"].queryset.order_by("name")

    def clean_kind(self):
        kind = self.cleaned_data["kind"]
        if self.instance.pk and self.instance.kind != kind and self.instance.movements.exists():
            raise ValidationError("No puedes cambiar el tipo de un ítem que ya tiene movimientos.")
        return kind

class MovementForm(forms.ModelForm):
    class Meta:
        model = FinancialMovement
        fields = ["item", "description", "amount", "movement_date", "payment_method", "notes"]
        widgets = {"movement_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"), "amount": forms.NumberInput(attrs={"step": "0.01", "min": "0.01"})}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        # Django locale formatting can emit dd/mm/yyyy, which HTML date inputs reject.
        self.fields["movement_date"].localize = False
        self.fields["movement_date"].widget.is_localized = False
        if not self.instance.pk and not self.is_bound:
            self.initial.setdefault("movement_date", timezone.localdate())
        items = FinancialItem.objects.filter(is_active=True, project__is_active=True)
        if user and not user.is_superuser: items = items.filter(project__members=user)
        self.fields["item"].queryset = items.select_related("project").order_by("project__name", "name")
        self.fields["item"].widget.attrs["class"] = "form-select"
        for name in ("description", "amount", "movement_date"):
            self.fields[name].widget.attrs["class"] = "form-control"
        self.fields["payment_method"].widget.attrs["class"] = "form-select"
        self.fields["notes"].widget.attrs.update({"class": "form-control", "rows": 2})
