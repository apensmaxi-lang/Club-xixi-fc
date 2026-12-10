from functools import wraps
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import logout
from django.contrib.auth.views import redirect_to_login
from django.urls import reverse
from django.utils import timezone

from .models import SesionUsuario


def sesion_requerida(view_func):
    """Protege una vista HTML con el usuario y su sesión persistente en BD."""

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        session_id = request.session.get("xixi_sesion_id")
        if not request.user.is_authenticated or not session_id:
            return redirect_to_login(
                request.get_full_path(), login_url=reverse("jugadoresapp:login")
            )

        now = timezone.now()
        sesion = SesionUsuario.objects.filter(
            pk=session_id,
            usuario=request.user,
            tipo=SesionUsuario.Tipo.WEB,
            clave_sesion_web=request.session.session_key,
            revocada_en__isnull=True,
            expira_en__gt=now,
        ).first()
        if sesion is None:
            logout(request)
            return redirect_to_login(
                request.get_full_path(), login_url=reverse("jugadoresapp:login")
            )

        sesion.ultima_actividad = now
        sesion.expira_en = now + timedelta(seconds=settings.WEB_SESSION_IDLE_TIMEOUT)
        request.session.set_expiry(settings.SESSION_COOKIE_AGE)
        sesion.save(update_fields=["ultima_actividad", "expira_en"])
        return view_func(request, *args, **kwargs)

    return wrapper
