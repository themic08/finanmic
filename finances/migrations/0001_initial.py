import decimal
import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(
            name="Project",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=120, verbose_name="nombre")),
                ("description", models.TextField(blank=True, verbose_name="descripción")),
                ("initial_balance", models.DecimalField(decimal_places=2, default=decimal.Decimal("0.00"), max_digits=12, validators=[django.core.validators.MinValueValidator(decimal.Decimal("0.00"))], verbose_name="saldo inicial")),
                ("start_date", models.DateField(verbose_name="fecha de inicio")),
                ("end_date", models.DateField(blank=True, null=True, verbose_name="fecha de finalización")),
                ("is_active", models.BooleanField(default=True, verbose_name="activo")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("members", models.ManyToManyField(blank=True, related_name="finance_projects", to=settings.AUTH_USER_MODEL, verbose_name="usuarios asignados")),
            ],
            options={"ordering": ["-is_active", "-start_date", "name"]},
        ),
        migrations.CreateModel(
            name="FinancialItem",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=120, verbose_name="nombre")),
                ("kind", models.CharField(choices=[("INCOME", "Ingreso"), ("EXPENSE", "Gasto")], max_length=8, verbose_name="tipo")),
                ("planned_amount", models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True, validators=[django.core.validators.MinValueValidator(decimal.Decimal("0.00"))], verbose_name="presupuesto o ingreso esperado")),
                ("description", models.TextField(blank=True, verbose_name="descripción")),
                ("is_active", models.BooleanField(default=True, verbose_name="activo")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("project", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="items", to="finances.project", verbose_name="proyecto")),
            ],
            options={"ordering": ["kind", "name"]},
        ),
        migrations.CreateModel(
            name="FinancialMovement",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("description", models.CharField(max_length=160, verbose_name="descripción")),
                ("amount", models.DecimalField(decimal_places=2, max_digits=12, validators=[django.core.validators.MinValueValidator(decimal.Decimal("0.01"))], verbose_name="valor")),
                ("movement_date", models.DateField(verbose_name="fecha")),
                ("payment_method", models.CharField(choices=[("CASH", "Efectivo"), ("BANK", "Banco"), ("CARD", "Tarjeta"), ("OTHER", "Otro")], default="CASH", max_length=5, verbose_name="medio")),
                ("notes", models.TextField(blank=True, verbose_name="observación")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="created_movements", to=settings.AUTH_USER_MODEL)),
                ("item", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="movements", to="finances.financialitem", verbose_name="ítem")),
            ],
            options={"ordering": ["-movement_date", "-created_at"]},
        ),
        migrations.AddConstraint(
            model_name="financialitem",
            constraint=models.UniqueConstraint(fields=("project", "name", "kind"), name="unique_item_name_per_project_kind"),
        ),
        migrations.AddIndex(
            model_name="financialmovement",
            index=models.Index(fields=["movement_date"], name="finances_f_movement_2e09f1_idx"),
        ),
    ]
