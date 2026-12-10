from datetime import timedelta

from django import forms
from django.conf import settings
from django.contrib.auth import logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect
from django.utils import timezone
from django.views.decorators.http import require_POST

from .login_security import (
    bloqueo_activo,
    limpiar_fallos_login,
    mensaje_bloqueo,
    registrar_fallo_login,
)
from .models import SesionUsuario
from .password_validators import validar_complejidad_password


class XixiAuthenticationForm(AuthenticationForm):
    username = forms.CharField(
        label="Usuario",
        max_length=35,
        strip=True,
        widget=forms.TextInput(
            attrs={"autocomplete": "username", "maxlength": "35"}
        ),
    )
    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": "Usuario o contraseña incorrectos.",
        "inactive": "Esta cuenta está inactiva.",
    }
    password = forms.CharField(
        label="Contraseña",
        strip=False,
        validators=[validar_complejidad_password],
        widget=forms.PasswordInput(
            attrs={"autocomplete": "current-password", "minlength": "8"}
        ),
    )


class PersistentLoginView(LoginView):
    """Login web persistente con expiración deslizante por inactividad."""

    template_name = "jugadoresapp/login.html"
    next_page = "jugadoresapp:inicio"
    authentication_form = XixiAuthenticationForm

    def form_valid(self, form):
        username = form.cleaned_data.get("username", "")
        bloqueo = bloqueo_activo(self.request, username)
        if bloqueo:
            form.add_error(None, mensaje_bloqueo(bloqueo))
            return super().form_invalid(form)

        limpiar_fallos_login(self.request, username)

        previous_key = self.request.session.session_key
        if previous_key:
            SesionUsuario.objects.filter(
                clave_sesion_web=previous_key,
                revocada_en__isnull=True,
            ).update(revocada_en=timezone.now())

        response = super().form_valid(form)
        self.request.session.set_expiry(settings.SESSION_COOKIE_AGE)
        ahora = timezone.now()
        session = SesionUsuario.objects.create(
            usuario=self.request.user,
            tipo=SesionUsuario.Tipo.WEB,
            clave_sesion_web=self.request.session.session_key,
            expira_en=ahora + timedelta(seconds=settings.WEB_SESSION_IDLE_TIMEOUT),
            user_agent=self.request.META.get("HTTP_USER_AGENT", "")[:255],
        )
        self.request.session["xixi_sesion_id"] = str(session.pk)
        return response

    def form_invalid(self, form):
        username = form.cleaned_data.get("username") or self.request.POST.get(
            "username", ""
        )
        if username:
            bloqueo = bloqueo_activo(self.request, username)
            if bloqueo:
                form.add_error(None, mensaje_bloqueo(bloqueo))
            else:
                intento = registrar_fallo_login(self.request, username)
                if intento.bloqueado_hasta and intento.bloqueado_hasta > timezone.now():
                    form.add_error(None, mensaje_bloqueo(intento))
        return super().form_invalid(form)


@require_POST
def web_logout(request):
    session_id = request.session.get("xixi_sesion_id")
    if request.user.is_authenticated and session_id:
        SesionUsuario.objects.filter(
            pk=session_id,
            usuario=request.user,
            tipo=SesionUsuario.Tipo.WEB,
            revocada_en__isnull=True,
        ).update(revocada_en=timezone.now())
    logout(request)
    return redirect("jugadoresapp:login")
