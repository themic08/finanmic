# Mis Finanzas

Aplicación Django en español para controlar proyectos, ingresos, gastos, presupuestos y saldo disponible. Usa SQLite local y PostgreSQL con `DATABASE_URL` en producción.

## Ejecutar localmente

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export SECRET_KEY='una-clave-local-larga-y-aleatoria'  # opcional para desarrollo local
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Abre http://127.0.0.1:8000/. No hay registro público. Crea usuarios desde **Administración**; asigna cada usuario a sus proyectos. Los superusuarios pueden acceder a todos los proyectos.

## Despliegue en Render

`render.yaml` configura el servicio web y PostgreSQL. En Render usa **New + > Blueprint** y selecciona este repositorio. Al terminar el primer despliegue, crea el usuario administrador desde la Shell del servicio con `python manage.py createsuperuser`. Guarda la contraseña de forma segura. La base PostgreSQL del Blueprint es persistente; confirma las condiciones y el costo vigentes del plan antes de aceptar el despliegue.

Las variables `SECRET_KEY`, `DATABASE_URL`, `DEBUG` y `ALLOWED_HOSTS` se configuran en Render. La URL pública se asigna al crear el servicio.
