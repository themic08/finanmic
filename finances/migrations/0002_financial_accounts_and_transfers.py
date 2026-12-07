import decimal
import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("finances", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="FinancialAccount",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=120, verbose_name="nombre")),
                ("account_type", models.CharField(choices=[("CASH", "Efectivo"), ("BANK", "Cuenta bancaria"), ("SAVINGS", "Ahorros"), ("OTHER", "Otra")], default="BANK", max_length=8, verbose_name="tipo")),
                ("opening_balance", models.DecimalField(decimal_places=2, default=decimal.Decimal("0.00"), max_digits=12, validators=[django.core.validators.MinValueValidator(decimal.Decimal("0.00"))], verbose_name="saldo al registrar la cuenta")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("project", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="accounts", to="finances.project", verbose_name="proyecto")),
            ],
            options={"ordering": ["account_type", "name"]},
        ),
        migrations.AddConstraint(
            model_name="financialaccount",
            constraint=models.UniqueConstraint(fields=("project", "name"), name="unique_account_name_per_project"),
        ),
        migrations.AddField(
            model_name="financialmovement",
            name="account",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="movements", to="finances.financialaccount", verbose_name="cuenta"),
        ),
        migrations.CreateModel(
            name="FinancialTransfer",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("amount", models.DecimalField(decimal_places=2, max_digits=12, validators=[django.core.validators.MinValueValidator(decimal.Decimal("0.01"))], verbose_name="valor")),
                ("transfer_date", models.DateField(verbose_name="fecha")),
                ("notes", models.CharField(blank=True, max_length=160, verbose_name="detalle")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="created_financial_transfers", to=settings.AUTH_USER_MODEL)),
                ("from_account", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="transfers_out", to="finances.financialaccount", verbose_name="cuenta de origen")),
                ("to_account", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="transfers_in", to="finances.financialaccount", verbose_name="cuenta de destino")),
            ],
            options={"ordering": ["-transfer_date", "-created_at"]},
        ),
    ]
