from datetime import timedelta
import math

from django.db import transaction
from django.utils import timezone

from .models import IntentoLogin

MAX_INTENTOS_LOGIN = 3
DURACION_BLOQUEO = timedelta(minutes=15)


def identidad_login(request, username):
    username_key = str(username or "").strip().casefold()[:150]
    ip_address = request.META.get("REMOTE_ADDR") or "127.0.0.1"
    return username_key, ip_address


def bloqueo_activo(request, username):
    username_key, ip_address = identidad_login(request, username)
    intento = IntentoLogin.objects.filter(
        username_key=username_key,
        ip_address=ip_address,
    ).first()
    if intento and intento.bloqueado_hasta and intento.bloqueado_hasta > timezone.now():
        return intento
    return None


def registrar_fallo_login(request, username):
    username_key, ip_address = identidad_login(request, username)
    ahora = timezone.now()

    with transaction.atomic():
        intento, _ = IntentoLogin.objects.select_for_update().get_or_create(
            username_key=username_key,
            ip_address=ip_address,
            defaults={"ventana_inicio": ahora},
        )

        if intento.bloqueado_hasta and intento.bloqueado_hasta > ahora:
            return intento

        ventana_vencida = ahora - intento.ventana_inicio >= DURACION_BLOQUEO
        bloqueo_vencido = (
            intento.bloqueado_hasta is not None
            and intento.bloqueado_hasta <= ahora
        )
        if ventana_vencida or bloqueo_vencido:
            intento.intentos = 0
            intento.ventana_inicio = ahora
            intento.bloqueado_hasta = None

        intento.intentos += 1
        if intento.intentos >= MAX_INTENTOS_LOGIN:
            intento.bloqueado_hasta = ahora + DURACION_BLOQUEO
        intento.save(
            update_fields=[
                "intentos",
                "ventana_inicio",
                "bloqueado_hasta",
                "actualizado_en",
            ]
        )
        return intento


def limpiar_fallos_login(request, username):
    username_key, ip_address = identidad_login(request, username)
    IntentoLogin.objects.filter(
        username_key=username_key,
        ip_address=ip_address,
    ).delete()


def mensaje_bloqueo(intento):
    segundos = max(0, (intento.bloqueado_hasta - timezone.now()).total_seconds())
    minutos = max(1, math.ceil(segundos / 60))
    return (
        f"Se alcanzó el máximo de {MAX_INTENTOS_LOGIN} intentos. "
        f"Intenta nuevamente en {minutos} minutos."
    )
