from datetime import date
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.db.models import ProtectedError
from django.test import TestCase
from django.urls import reverse
from .models import Project, FinancialItem, FinancialMovement

User = get_user_model()

class FinanceTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", password="safe-password-123")
        self.other = User.objects.create_user(username="other", password="safe-password-123")
        self.project = Project.objects.create(name="Casa", start_date=date(2026, 1, 1), initial_balance=Decimal("100.00"))
        self.project.members.add(self.owner)
        self.food = FinancialItem.objects.create(project=self.project, name="Comida", kind="EXPENSE", planned_amount=Decimal("50.00"))
        self.salary = FinancialItem.objects.create(project=self.project, name="Sueldo", kind="INCOME", planned_amount=Decimal("200.00"))

    def movement(self, item, amount="10.00", **kwargs):
        return FinancialMovement.objects.create(item=item, description="Movimiento", amount=Decimal(amount), movement_date=date(2026, 2, 1), created_by=self.owner, **kwargs)

    def test_login_and_private_dashboard(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
        self.client.login(username="owner", password="safe-password-123")
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)

    def test_project_scope_blocks_other_user(self):
        self.client.login(username="other", password="safe-password-123")
        self.assertEqual(self.client.get(reverse("project_edit", args=[self.project.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("movement_create")).status_code, 200)

    def test_movement_crud_updates_totals_once(self):
        self.client.login(username="owner", password="safe-password-123")
        response = self.client.post(reverse("movement_create"), {"item": self.food.pk, "description": "Supermaxi", "amount": "20.73", "movement_date": "2026-02-01", "payment_method": "CARD", "notes": ""})
        self.assertEqual(response.status_code, 302)
        movement = FinancialMovement.objects.get(description="Supermaxi")
        self.assertEqual(self.project.current_balance, Decimal("79.27"))
        self.assertEqual(self.food.available, Decimal("29.27"))
        self.client.post(reverse("movement_edit", args=[movement.pk]), {"item": self.food.pk, "description": "Compra", "amount": "18.00", "movement_date": "2026-02-02", "payment_method": "CASH", "notes": ""})
        movement.refresh_from_db()
        self.assertEqual(movement.description, "Compra")
        self.assertEqual(self.project.current_balance, Decimal("82.00"))
        self.client.post(reverse("movement_delete", args=[movement.pk]))
        self.assertFalse(FinancialMovement.objects.filter(pk=movement.pk).exists())
        self.assertEqual(self.project.current_balance, Decimal("100.00"))

    def test_financial_calculations_and_overspend(self):
        self.movement(self.food, "60.00")
        self.movement(self.salary, "125.00")
        self.assertEqual(self.project.current_balance, Decimal("165.00"))
        self.assertEqual(self.food.available, Decimal("-10.00"))
        self.assertEqual(self.project.budget_remaining, Decimal("0.00"))
        self.assertEqual(self.project.income_pending, Decimal("75.00"))
        self.assertEqual(self.project.projected_balance, Decimal("240.00"))

    def test_related_records_are_protected(self):
        self.movement(self.food)
        with self.assertRaises(ProtectedError): self.food.delete()
        with self.assertRaises(ProtectedError): self.project.delete()

    def test_item_type_is_immutable_after_movements(self):
        self.movement(self.food)
        self.client.login(username="owner", password="safe-password-123")
        response = self.client.post(reverse("item_edit", args=[self.food.pk]), {"project": self.project.pk, "name": "Comida", "kind": "INCOME", "planned_amount": "50.00", "description": ""})
        self.assertEqual(response.status_code, 200)
        self.food.refresh_from_db()
        self.assertEqual(self.food.kind, FinancialItem.EXPENSE)
