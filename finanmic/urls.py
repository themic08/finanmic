from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path
from finances import views

admin.site.site_header = "FinanMic"
admin.site.site_title = "FinanMic"
admin.site.index_title = "Administración de FinanMic"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("accounts/password_change/", auth_views.PasswordChangeView.as_view(template_name="registration/password_change.html", success_url="/"), name="password_change"),
    path("", views.dashboard, name="dashboard"),
    path("proyectos/", views.projects, name="projects"),
    path("proyectos/nuevo/", views.project_create, name="project_create"),
    path("proyectos/<int:project_id>/", views.project_edit, name="project_edit"),
    path("proyectos/<int:project_id>/archivar/", views.project_archive, name="project_archive"),
    path("items/nuevo/", views.item_create, name="item_create"),
    path("items/<int:item_id>/", views.item_detail, name="item_detail"),
    path("items/<int:item_id>/editar/", views.item_edit, name="item_edit"),
    path("items/<int:item_id>/desactivar/", views.item_archive, name="item_archive"),
    path("items/<int:item_id>/eliminar/", views.item_delete, name="item_delete"),
    path("proyectos/<int:project_id>/reparto/", views.balance_distribution, name="balance_distribution"),
    path("proyectos/<int:project_id>/transferir-saldo/", views.transfer_budget, name="transfer_budget"),
    path("movimientos/", views.movements, name="movements"),
    path("movimientos/nuevo/", views.movement_create, name="movement_create"),
    path("movimientos/<int:movement_id>/editar/", views.movement_edit, name="movement_edit"),
    path("movimientos/<int:movement_id>/eliminar/", views.movement_delete, name="movement_delete"),
]
