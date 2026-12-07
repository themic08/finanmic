from django.contrib import admin
from django.db.models import Count
from django.core.exceptions import ValidationError
from .models import Project, FinancialItem, FinancialMovement

@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("name", "start_date", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)
    filter_horizontal = ("members",)

@admin.register(FinancialItem)
class FinancialItemAdmin(admin.ModelAdmin):
    list_display = ("name", "project", "kind", "planned_amount", "is_active")
    list_filter = ("kind", "is_active")
    search_fields = ("name", "project__name")

    def save_model(self, request, obj, form, change):
        if change:
            old = FinancialItem.objects.get(pk=obj.pk)
            if old.kind != obj.kind and old.movements.exists():
                raise ValidationError("No se puede cambiar el tipo de un ítem con movimientos.")
        super().save_model(request, obj, form, change)

@admin.register(FinancialMovement)
class FinancialMovementAdmin(admin.ModelAdmin):
    list_display = ("description", "item", "amount", "movement_date", "created_by")
    list_filter = ("item__kind", "movement_date", "payment_method")
    search_fields = ("description", "item__name")
