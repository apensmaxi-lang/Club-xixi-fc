from django.contrib import admin

from .models import Jugador, SesionUsuario


@admin.register(Jugador)
class JugadorAdmin(admin.ModelAdmin):
    list_display = ("dorsal", "nombre", "apellido", "edad", "altura_cm", "peso_kg", "posicion", "pierna_buena")
    list_filter = ("posicion", "pierna_buena")
    search_fields = ("nombre", "apellido")
    ordering = ("dorsal",)


@admin.register(SesionUsuario)
class SesionUsuarioAdmin(admin.ModelAdmin):
    list_display = (
        "usuario",
        "tipo",
        "creada_en",
        "ultima_actividad",
        "expira_en",
        "revocada_en",
    )
    list_filter = ("tipo", "revocada_en")
    search_fields = ("usuario__username", "id", "access_jti", "refresh_jti")
    readonly_fields = (
        "id",
        "usuario",
        "tipo",
        "clave_sesion_web",
        "access_jti",
        "refresh_jti",
        "user_agent",
        "creada_en",
        "ultima_actividad",
        "expira_en",
    )
    actions = ("revocar_sesiones",)

    @admin.action(description="Revocar sesiones seleccionadas")
    def revocar_sesiones(self, request, queryset):
        from django.utils import timezone

        queryset.filter(revocada_en__isnull=True).update(revocada_en=timezone.now())
