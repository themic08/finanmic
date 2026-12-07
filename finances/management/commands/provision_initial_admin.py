import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Crea la cuenta administradora inicial a partir de variables de entorno."

    def handle(self, *args, **options):
        username = os.environ.get("INITIAL_ADMIN_USERNAME")
        password = os.environ.get("INITIAL_ADMIN_PASSWORD")
        if not username or not password:
            raise CommandError("Configura INITIAL_ADMIN_USERNAME e INITIAL_ADMIN_PASSWORD.")

        user_model = get_user_model()
        if user_model.objects.filter(is_superuser=True).exists():
            self.stdout.write("Ya existe una cuenta administradora; no se realizaron cambios.")
            return
        if user_model.objects.filter(username=username).exists():
            raise CommandError(f"El usuario {username!r} ya existe y no es administrador.")

        user_model.objects.create_superuser(username=username, password=password)
        self.stdout.write("Cuenta administradora inicial creada.")
