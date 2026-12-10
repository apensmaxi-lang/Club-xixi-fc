from datetime import timedelta

from django.conf import settings
from django.contrib.auth import logout
from django.utils import timezone

from .models import SesionUsuario


class SesionUsuarioInactividadMiddleware:
    """Renueva actividad de la sesión web y cierra sesiones vencidas."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            session_id = request.session.get("xixi_sesion_id")
            if session_id:
                ahora = timezone.now()
                sesion = SesionUsuario.objects.filter(
                    pk=session_id,
                    usuario=request.user,
                    tipo=SesionUsuario.Tipo.WEB,
                    clave_sesion_web=request.session.session_key,
                    revocada_en__isnull=True,
                    expira_en__gt=ahora,
                ).first()
                if sesion is None:
                    logout(request)
                else:
                    sesion.ultima_actividad = ahora
                    sesion.expira_en = ahora + timedelta(
                        seconds=settings.WEB_SESSION_IDLE_TIMEOUT
                    )
                    sesion.save(update_fields=["ultima_actividad", "expira_en"])
                    request.session.set_expiry(settings.SESSION_COOKIE_AGE)

        return self.get_response(request)
