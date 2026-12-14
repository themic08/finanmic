from calendar import monthrange
from django import forms
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.utils import timezone
from .models import Project, FinancialItem, FinancialMovement

class OwnerLockedCheckboxSelectMultiple(forms.CheckboxSelectMultiple):
    owner_id = None

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex=subindex, attrs=attrs)
        if self.owner_id is not None and str(option["value"]) == str(self.owner_id):
            option["attrs"]["disabled"] = True
            option["attrs"]["data-owner"] = "true"
        return option


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ["name", "description", "start_date", "end_date", "initial_balance", "members"]
        widgets = {"start_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"), "end_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"), "members": OwnerLockedCheckboxSelectMultiple(attrs={"class": "form-check-input"})}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        User = get_user_model()
        self.owner_id = self.instance.owner_id if self.instance.pk else (user.pk if user else None)
        assigned = set(self.instance.members.values_list("pk", flat=True)) if self.instance.pk else set()
        if self.owner_id:
            assigned.add(self.owner_id)
        self.fields["members"].queryset = User.objects.filter(
            Q(is_active=True) | Q(pk__in=assigned)
        ).order_by("first_name", "last_name", "username")
        self.fields["members"].widget.owner_id = self.owner_id
        if not self.is_bound:
            selected_members = list(assigned)
            if self.owner_id and self.owner_id not in selected_members:
                selected_members.append(self.owner_id)
            self.initial["members"] = selected_members
            if not self.instance.pk:
                today = timezone.localdate()
                self.initial.setdefault("start_date", today.replace(day=1))
                self.initial.setdefault("end_date", today.replace(day=monthrange(today.year, today.month)[1]))
        self.fields["members"].label_from_instance = lambda member: (f"{member.get_full_name()} ({member.get_username()})" if member.get_full_name() else member.get_username())
        self.fields["members"].help_text = "Busca por nombre o usuario. El propietario permanece asignado."


class ItemForm(forms.ModelForm):
    class Meta:
        model = FinancialItem
        fields = ["project", "name", "kind", "planned_amount", "icon", "description"]
        widgets = {"planned_amount": forms.NumberInput(attrs={"step": "0.01", "min": "0"})}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user and not user.is_superuser:
            self.fields["project"].queryset = Project.objects.filter(Q(members=user) | Q(owner=user), is_active=True).distinct()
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
        if user and not user.is_superuser: items = items.filter(Q(project__members=user) | Q(project__owner=user))
        self.fields["item"].queryset = items.distinct().select_related("project").order_by("project__name", "name")
        self.fields["item"].widget.attrs["class"] = "form-select"
        for name in ("description", "amount", "movement_date"):
            self.fields[name].widget.attrs["class"] = "form-control"
        self.fields["payment_method"].widget.attrs["class"] = "form-select"
        self.fields["notes"].widget.attrs.update({"class": "form-control", "rows": 2})
