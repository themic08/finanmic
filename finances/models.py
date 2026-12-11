from decimal import Decimal
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Sum, Q

class Project(models.Model):
    name = models.CharField("nombre", max_length=120)
    description = models.TextField("descripción", blank=True)
    initial_balance = models.DecimalField("saldo inicial", max_digits=12, decimal_places=2, default=Decimal("0.00"), validators=[MinValueValidator(Decimal("0.00"))])
    start_date = models.DateField("fecha de inicio")
    end_date = models.DateField("fecha de finalización", null=True, blank=True)
    is_active = models.BooleanField("activo", default=True)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="owned_finance_projects", verbose_name="propietario", null=True, blank=True)
    members = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name="finance_projects", verbose_name="usuarios asignados", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_active", "-start_date", "name"]

    def __str__(self): return self.name

    def totals(self, start=None, end=None):
        movements = FinancialMovement.objects.filter(item__project=self)
        if start: movements = movements.filter(movement_date__gte=start)
        if end: movements = movements.filter(movement_date__lte=end)
        sums = movements.aggregate(
            income=Sum("amount", filter=Q(item__kind=FinancialItem.INCOME)),
            expense=Sum("amount", filter=Q(item__kind=FinancialItem.EXPENSE)),
        )
        income = sums["income"] or Decimal("0.00")
        expense = sums["expense"] or Decimal("0.00")
        return {"income": income, "expense": expense, "net": income - expense}

    @property
    def current_balance(self):
        totals = self.totals()
        return self.initial_balance + totals["income"] - totals["expense"]

    @property
    def budget_remaining(self):
        value = Decimal("0.00")
        for item in self.items.filter(kind=FinancialItem.EXPENSE, is_active=True):
            value += max(item.available, Decimal("0.00"))
        return value

    @property
    def budget_total(self):
        return self.items.filter(kind=FinancialItem.EXPENSE, is_active=True).aggregate(total=Sum("planned_amount"))["total"] or Decimal("0.00")

    @property
    def income_pending(self):
        value = Decimal("0.00")
        for item in self.items.filter(kind=FinancialItem.INCOME, is_active=True):
            value += max(item.pending, Decimal("0.00"))
        return value

    @property
    def projected_balance(self):
        return self.current_balance + self.income_pending - self.budget_remaining

ITEM_ICON_CHOICES = [
    ("🏠", "Hogar"), ("🛒", "Supermercado"), ("🍽️", "Alimentación"), ("🍔", "Restaurante"),
    ("👕", "Ropa"), ("🩺", "Salud"), ("💊", "Medicamentos"), ("🎓", "Educación"),
    ("👨‍👩‍👧‍👦", "Familia"), ("🧒", "Hijos"), ("🐾", "Mascotas"), ("🚌", "Transporte"),
    ("🚗", "Vehículos"), ("⛽", "Combustible"), ("💻", "Tecnología"), ("🌐", "Internet"),
    ("📱", "Telefonía"), ("💡", "Electricidad"), ("💧", "Agua"), ("🎬", "Entretenimiento"),
    ("📺", "Suscripciones"), ("🎮", "Videojuegos"), ("⚽", "Deportes"), ("✈️", "Viajes"),
    ("🏖️", "Vacaciones"), ("🎁", "Regalos"), ("🎉", "Celebraciones"), ("🏦", "Bancos"),
    ("💳", "Tarjetas"), ("💵", "Efectivo"), ("🤝", "Préstamos"), ("📉", "Deudas"),
    ("💼", "Sueldo"), ("🧑‍💻", "Trabajo"), ("🏪", "Negocio"), ("🐖", "Ahorros"),
    ("📈", "Inversiones"), ("🧾", "Impuestos"), ("🏥", "Seguro"), ("🧹", "Limpieza"),
    ("🛠️", "Mantenimiento"), ("🪑", "Muebles"), ("🏡", "Alquiler"), ("🚕", "Taxi"),
    ("🚆", "Tren"), ("🛫", "Boletos"), ("☕", "Café"), ("🥦", "Frutas y verduras"),
    ("🍞", "Panadería"), ("🥩", "Carnicería"), ("🧸", "Juguetes"), ("📚", "Libros"),
    ("🎭", "Cultura"), ("💇", "Cuidado personal"), ("🧴", "Higiene"), ("📦", "Otros"),
    ("💰", "Otros ingresos"), ("🔧", "Otros gastos"), ("🍼", "Cuidado infantil"),
    ("🧳", "Equipaje"), ("🎂", "Cumpleaños"), ("💒", "Boda"), ("🛍️", "Compras"),
]

class FinancialItem(models.Model):
    INCOME, EXPENSE = "INCOME", "EXPENSE"
    KIND_CHOICES = [(INCOME, "Ingreso"), (EXPENSE, "Gasto")]
    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="items", verbose_name="proyecto")
    name = models.CharField("nombre", max_length=120)
    kind = models.CharField("tipo", max_length=8, choices=KIND_CHOICES)
    planned_amount = models.DecimalField("presupuesto o ingreso esperado", max_digits=12, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(Decimal("0.00"))])
    icon = models.CharField("icono", max_length=8, choices=ITEM_ICON_CHOICES, default="📦")
    balance_allocation = models.DecimalField("saldo asignado", max_digits=12, decimal_places=2, default=Decimal("0.00"), validators=[MinValueValidator(Decimal("0.00"))])
    description = models.TextField("descripción", blank=True)
    is_active = models.BooleanField("activo", default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["kind", "name"]
        constraints = [models.UniqueConstraint(fields=["project", "name", "kind"], name="unique_item_name_per_project_kind")]

    def __str__(self): return f"{self.name} ({self.project})"

    @property
    def actual(self):
        if hasattr(self, "dashboard_actual"):
            return self.dashboard_actual or Decimal("0.00")
        return self.movements.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

    @property
    def available(self):
        return (self.planned_amount or Decimal("0.00")) - self.actual

    @property
    def pending(self):
        return (self.planned_amount or Decimal("0.00")) - self.actual

    @property
    def percent_used(self):
        if not self.planned_amount: return 0
        return self.actual * 100 / self.planned_amount

class FinancialMovement(models.Model):
    PAYMENT_CHOICES = [("CASH", "Efectivo"), ("BANK", "Banco"), ("CARD", "Tarjeta"), ("OTHER", "Otro")]
    item = models.ForeignKey(FinancialItem, on_delete=models.PROTECT, related_name="movements", verbose_name="ítem")
    description = models.CharField("descripción", max_length=160)
    amount = models.DecimalField("valor", max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    movement_date = models.DateField("fecha")
    payment_method = models.CharField("medio", max_length=5, choices=PAYMENT_CHOICES, default="CASH")
    notes = models.TextField("observación", blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_movements")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-movement_date", "-created_at"]
        indexes = [models.Index(fields=["movement_date"])]

    def __str__(self): return f"{self.description}: {self.amount}"
