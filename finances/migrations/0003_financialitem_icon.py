from django.db import migrations, models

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

class Migration(migrations.Migration):
    dependencies = [("finances", "0002_balance_allocation")]
    operations = [
        migrations.AddField(
            model_name="financialitem",
            name="icon",
            field=models.CharField(
                choices=ITEM_ICON_CHOICES,
                default="📦",
                max_length=8,
                verbose_name="icono",
            ),
        ),
    ]
