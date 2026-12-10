from decimal import Decimal
import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.utils import timezone

solo_letras = RegexValidator(
    regex=r"^[A-Za-zÁÉÍÓÚáéíóúÑñÜü' -]+$",
    message="Solo se permiten letras y espacios.",
)


class Jugador(models.Model):
    """Jugador del club. Campos: nombre, apellido, dorsal, edad, altura, peso,
    posición y pierna buena."""

    class Posicion(models.TextChoices):
        PORTERO = "PORTERO", "Portero"
        DEFENSA = "DEFENSA", "Defensa"
        MEDIO = "MEDIOCAMPISTA", "Mediocampista"
        DELANTERO = "DELANTERO", "Delantero"

    class Pierna(models.TextChoices):
        DERECHA = "DERECHA", "Derecha"
        IZQUIERDA = "IZQUIERDA", "Izquierda"
        AMBIDIESTRO = "AMBIDIESTRO", "Ambidiestro"

    nombre = models.CharField(max_length=50, validators=[solo_letras])
    apellido = models.CharField(max_length=50, validators=[solo_letras])
    dorsal = models.PositiveSmallIntegerField(
        unique=True,
        validators=[MinValueValidator(1), MaxValueValidator(99)],
        help_text="Número entre 1 y 99, único en el club.",
    )
    edad = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(5), MaxValueValidator(60)],
        verbose_name="Edad (años)",
        help_text="Entre 5 y 60 años.",
    )
    altura_cm = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(100), MaxValueValidator(230)],
        verbose_name="Altura (cm)",
        help_text="Entre 100 y 230 cm.",
    )
    peso_kg = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        validators=[MinValueValidator(Decimal("20")), MaxValueValidator(Decimal("150"))],
        verbose_name="Peso (kg)",
        help_text="Entre 20 y 150 kg (puedes usar un decimal, ej. 72.5).",
    )
    posicion = models.CharField(max_length=20, choices=Posicion.choices, verbose_name="Posición")
    pierna_buena = models.CharField(max_length=12, choices=Pierna.choices, verbose_name="Pierna buena")

    class Meta:
        ordering = ["apellido", "nombre"]
        verbose_name_plural = "jugadoresapp"

    def __str__(self):
        return f"{self.nombre} {self.apellido} (#{self.dorsal})"

    @property
    def nombre_completo(self):
        return f"{self.nombre} {self.apellido}"


class SesionUsuario(models.Model):
    """Registro revocable de una sesión web o de una pareja de tokens JWT."""

    class Tipo(models.TextChoices):
        WEB = "WEB", "Sesión web"
        API = "API", "Sesión API"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sesiones_xixi",
    )
    tipo = models.CharField(max_length=3, choices=Tipo.choices)
    clave_sesion_web = models.CharField(max_length=40, blank=True, db_index=True)
    access_jti = models.CharField(max_length=255, blank=True)
    refresh_jti = models.CharField(max_length=255, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    creada_en = models.DateTimeField(auto_now_add=True)
    ultima_actividad = models.DateTimeField(auto_now=True)
    expira_en = models.DateTimeField()
    revocada_en = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        ordering = ["-creada_en"]
        verbose_name = "sesión de usuario"
        verbose_name_plural = "sesiones de usuario"

    @property
    def activa(self):
        from django.utils import timezone

        return self.revocada_en is None and self.expira_en > timezone.now()

    def __str__(self):
        return f"{self.usuario} · {self.get_tipo_display()} · {self.id}"


class IntentoLogin(models.Model):
    """Contador de fallos por usuario e IP para limitar intentos de acceso."""

    username_key = models.CharField(max_length=150)
    ip_address = models.GenericIPAddressField()
    intentos = models.PositiveSmallIntegerField(default=0)
    ventana_inicio = models.DateTimeField(default=timezone.now)
    bloqueado_hasta = models.DateTimeField(null=True, blank=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("username_key", "ip_address"),
                name="uniq_login_attempt_user_ip",
            )
        ]
        verbose_name = "intento de inicio de sesión"
        verbose_name_plural = "intentos de inicio de sesión"

    def __str__(self):
        return f"{self.username_key} · {self.ip_address} · {self.intentos}"
