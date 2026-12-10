from datetime import timedelta
import uuid

from django.conf import settings
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.parsers import JSONParser
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.serializers import (
    TokenObtainPairSerializer,
    TokenRefreshSerializer,
)
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema

from .api_serializers import (
    CredencialesSerializer,
    MensajeSerializer,
    ParTokensSerializer,
    RefreshRequestSerializer,
    RefreshResponseSerializer,
    validar_complejidad_password,
)
from .jwt_auth import SessionJWTAuthentication
from .login_security import (
    bloqueo_activo,
    limpiar_fallos_login,
    mensaje_bloqueo,
    registrar_fallo_login,
)
from .models import SesionUsuario

class SessionTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Emite tokens ligados a una sesión que se puede revocar en la BD."""

    username = serializers.CharField(max_length=35, trim_whitespace=True)
    password = serializers.CharField(
        write_only=True,
        min_length=8,
        validators=[validar_complejidad_password],
    )

    def validate(self, attrs):
        data = super().validate(attrs)
        refresh = RefreshToken(data["refresh"])
        access = AccessToken(data["access"])
        session_id = uuid.uuid4()
        refresh["sid"] = str(session_id)
        access["sid"] = str(session_id)

        session = SesionUsuario.objects.create(
            id=session_id,
            usuario=self.user,
            tipo=SesionUsuario.Tipo.API,
            access_jti=access["jti"],
            refresh_jti=refresh["jti"],
            expira_en=timezone.now() + timedelta(seconds=settings.API_SESSION_IDLE_TIMEOUT),
            user_agent=self.context["request"].META.get("HTTP_USER_AGENT", "")[:255],
        )
        session.save(update_fields=["ultima_actividad"])
        data["refresh"] = str(refresh)
        data["access"] = str(access)
        return data


class SessionTokenRefreshSerializer(TokenRefreshSerializer):
    """Renueva tokens solo si la sesión asociada sigue activa."""

    def validate(self, attrs):
        try:
            refresh = self.token_class(attrs["refresh"])
        except TokenError as error:
            raise InvalidToken(error.args[0]) from error

        session = SesionUsuario.objects.filter(
            pk=refresh.get("sid"),
            usuario_id=refresh.get(api_settings.USER_ID_CLAIM),
            tipo=SesionUsuario.Tipo.API,
            refresh_jti=refresh.get("jti"),
            revocada_en__isnull=True,
            expira_en__gt=timezone.now(),
        ).first()
        if session is None:
            raise InvalidToken("El Refresh Token no pertenece a una sesión activa.")

        try:
            data = super().validate(attrs)
        except TokenError as error:
            raise InvalidToken(error.args[0]) from error

        renewed_refresh = RefreshToken(data.get("refresh", attrs["refresh"]))
        renewed_access = AccessToken(data["access"])
        renewed_refresh["sid"] = str(session.pk)
        renewed_access["sid"] = str(session.pk)

        session.refresh_jti = renewed_refresh["jti"]
        session.access_jti = renewed_access["jti"]
        session.expira_en = timezone.now() + timedelta(
            seconds=settings.API_SESSION_IDLE_TIMEOUT
        )
        session.save(
            update_fields=[
                "refresh_jti",
                "access_jti",
                "expira_en",
                "ultima_actividad",
            ]
        )
        data["access"] = str(renewed_access)
        if "refresh" in data:
            data["refresh"] = str(renewed_refresh)
        return data


class ApiTokenObtainPairView(TokenObtainPairView):
    serializer_class = SessionTokenObtainPairSerializer
    authentication_classes = []
    permission_classes = [AllowAny]
    parser_classes = [JSONParser]

    @swagger_auto_schema(
        operation_summary="Login JWT (POST /api/login/)",
        operation_description=(
            "Envía username (máximo 35 caracteres) y password en el cuerpo JSON. "
            "Ejemplo: {\"username\": \"usuario\", \"password\": "
            "\"Clave123!\"}. La respuesta entrega un Access Token de 5 minutos "
            "y un Refresh Token de 14 días ligados a una sesión persistida. "
            "Para probar otras operaciones, copia access y úsalo en Authorize "
            "con el prefijo Bearer. La sesión API vence tras 15 minutos sin actividad."
        ),
        request_body=CredencialesSerializer,
        responses={
            200: ParTokensSerializer,
            400: openapi.Response("Campos incompletos o inválidos"),
            401: openapi.Response("Credenciales incorrectas"),
            429: openapi.Response(
                "Máximo de 3 intentos; inicio bloqueado por 15 minutos"
            ),
        },
        security=[],
        tags=["Login"],
    )
    def post(self, request, *args, **kwargs):
        payload = request.data
        username = payload.get("username", "") if hasattr(payload, "get") else ""
        bloqueo = bloqueo_activo(request, username)
        if bloqueo:
            return Response(
                {"detail": mensaje_bloqueo(bloqueo)},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        try:
            response = super().post(request, *args, **kwargs)
        except APIException as error:
            if error.status_code in (
                status.HTTP_400_BAD_REQUEST,
                status.HTTP_401_UNAUTHORIZED,
            ) and username:
                intento = registrar_fallo_login(request, username)
                if intento.bloqueado_hasta and intento.bloqueado_hasta > timezone.now():
                    return Response(
                        {"detail": mensaje_bloqueo(intento)},
                        status=status.HTTP_429_TOO_MANY_REQUESTS,
                    )
            raise

        if response.status_code == status.HTTP_200_OK:
            limpiar_fallos_login(request, username)
        return response


class ApiTokenRefreshView(TokenRefreshView):
    serializer_class = SessionTokenRefreshSerializer
    authentication_classes = []
    permission_classes = [AllowAny]
    parser_classes = [JSONParser]

    @swagger_auto_schema(
        operation_summary="Renovar JWT",
        operation_description=(
            "Recibe el Refresh Token vigente de una sesión activa. Con rotación "
            "habilitada, invalida el refresh anterior y entrega un par nuevo."
        ),
        request_body=RefreshRequestSerializer,
        responses={
            200: RefreshResponseSerializer,
            401: openapi.Response("Refresh Token inválido, vencido o revocado"),
        },
        security=[],
        tags=["Autenticación"],
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class ApiLogoutView(APIView):
    authentication_classes = [SessionJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Cerrar sesión y revocar los JWT",
        operation_description=(
            "Revoca la sesión persistida. Desde ese momento, los Access y "
            "Refresh Tokens asociados dejan de autorizar solicitudes."
        ),
        responses={
            204: openapi.Response("Sesión revocada"),
            401: openapi.Response("Access Token ausente, inválido o vencido"),
        },
        security=[{"Bearer": []}],
        tags=["Autenticación"],
    )
    def post(self, request):
        session = request.xixi_sesion
        session.revocada_en = timezone.now()
        session.save(update_fields=["revocada_en", "ultima_actividad"])

        outstanding = OutstandingToken.objects.filter(jti=session.refresh_jti).first()
        if outstanding:
            BlacklistedToken.objects.get_or_create(token=outstanding)
        return Response(status=status.HTTP_204_NO_CONTENT)
