from django.urls import path

from . import auth_views, views

app_name = "jugadoresapp"

urlpatterns = [
    path("login/", auth_views.PersistentLoginView.as_view(), name="login"),
    path("logout/", auth_views.web_logout, name="logout"),
    path("", views.inicio, name="inicio"),
    path("jugadores/", views.lista, name="lista"),
    path("jugadores/nuevo/", views.crear, name="crear"),
    path("jugadores/<int:pk>/", views.detalle, name="detalle"),
    path("jugadores/<int:pk>/editar/", views.editar, name="editar"),
    path("jugadores/<int:pk>/eliminar/", views.eliminar, name="eliminar"),
]
