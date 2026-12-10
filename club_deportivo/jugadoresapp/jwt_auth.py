from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication

from .models import SesionUsuario


class SessionJWTAuthentication(JWTAuthentication):
    """Comprueba el JWT y que su sesión no haya expirado ni sido revocada."""

    def authenticate(self, request):
        authenticated = super().authenticate(request)
        if authenticated is None:
            return None

        user, token = authenticated
        now = timezone.now()
        session = SesionUsuario.objects.filter(
            pk=token.get("sid"),
            usuario=user,
            tipo=SesionUsuario.Tipo.API,
            access_jti=token.get("jti"),
            revocada_en__isnull=True,
            expira_en__gt=now,
        ).first()
        if session is None:
            raise AuthenticationFailed(
                "La sesión del token no existe, expiró o fue revocada."
            )

        session.ultima_actividad = now
        session.expira_en = now + timedelta(seconds=settings.API_SESSION_IDLE_TIMEOUT)
        session.save(update_fields=["ultima_actividad", "expira_en"])
        request.xixi_sesion = session
        return user, token
