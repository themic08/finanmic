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

`render.yaml` configura el servicio web y PostgreSQL en el plan gratuito para una vista previa. En Render usa **New + > Blueprint** y selecciona este repositorio. El servicio gratuito puede dormir por inactividad y la base gratuita vence a los 30 días; no guardes datos financieros reales en esta instancia. Para uso continuo, cambia ambos recursos a planes pagados y revisa el costo antes de desplegar.

Las variables `SECRET_KEY`, `DATABASE_URL`, `DEBUG` y `ALLOWED_HOSTS` se configuran en Render. El despliegue crea una cuenta inicial `admin` con una contraseña generada por Render; consulta `INITIAL_ADMIN_PASSWORD` en las variables del servicio y cámbiala después del primer inicio de sesión. La URL pública se asigna al crear el servicio.
