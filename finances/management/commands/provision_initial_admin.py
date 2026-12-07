import os

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from axes.utils import reset


BOOTSTRAP_MARKER = "finanmic-initial-admin-provisioned-v4"


class Command(BaseCommand):
    help = "Crea la cuenta administradora inicial a partir de variables de entorno."

    def handle(self, *args, **options):
        username = os.environ.get("INITIAL_ADMIN_USERNAME")
        password = os.environ.get("INITIAL_ADMIN_PASSWORD")
        if not username or not password:
            raise CommandError("Configura INITIAL_ADMIN_USERNAME e INITIAL_ADMIN_PASSWORD.")

        user_model = get_user_model()
        with transaction.atomic():
            if Group.objects.filter(name=BOOTSTRAP_MARKER).exists():
                self.stdout.write("La cuenta administradora inicial ya fue configurada.")
                return

            reset()
            user = user_model.objects.filter(username=username).first()
            if user is None:
                user = user_model(username=username)
            user.set_password(password)
            user.is_staff = True
            user.is_superuser = True
            user.is_active = True
            user.save()
            user.refresh_from_db()
            if not user.check_password(password):
                raise CommandError("No se pudo verificar la clave administradora guardada.")
            Group.objects.create(name=BOOTSTRAP_MARKER)

        self.stdout.write("Cuenta administradora inicial configurada.")
