from django.urls import path, re_path
from rest_framework import permissions
from drf_yasg import openapi
from drf_yasg.views import get_schema_view

from . import api_views, jwt_views


schema_view = get_schema_view(
    openapi.Info(
        title="Xixi FC API",
        default_version="v1",
        description=(
            "API REST de Xixi FC. Para probarla: ejecuta POST /api/login/ con "
            "username y password; copia el access de la respuesta; pulsa "
            "Authorize y pega `Bearer <access>`; después usa Try it out en "
            "Jugadores. El access dura 5 minutos y la sesión API vence tras "
            "15 minutos sin actividad. Refresh: POST /api/refresh/. Logout: "
            "POST /api/logout/."
        ),
    ),
    public=True,
    permission_classes=[permissions.AllowAny],
)

urlpatterns = [
    path("login/", jwt_views.ApiTokenObtainPairView.as_view(), name="api-login"),
    path("refresh/", jwt_views.ApiTokenRefreshView.as_view(), name="api-refresh"),
    path("logout/", jwt_views.ApiLogoutView.as_view(), name="api-logout"),
    path("jugadores/", api_views.JugadoresView.as_view(), name="api-jugadores"),
    path(
        "jugadores/<int:pk>/",
        api_views.JugadorDetalleView.as_view(),
        name="api-jugador",
    ),
    re_path(
        r"^docs/$",
        schema_view.with_ui("swagger", cache_timeout=0),
        name="schema-swagger-ui",
    ),
    re_path(
        r"^redoc/$",
        schema_view.with_ui("redoc", cache_timeout=0),
        name="schema-redoc",
    ),
    re_path(
        r"^schema(?P<format>\.json|\.yaml)$",
        schema_view.without_ui(cache_timeout=0),
        name="schema-json",
    ),
]
