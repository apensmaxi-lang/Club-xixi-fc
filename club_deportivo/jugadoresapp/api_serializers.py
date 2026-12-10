from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Jugador
from .password_validators import PasswordComplexityValidator


def validar_complejidad_password(value):
    try:
        PasswordComplexityValidator().validate(value)
    except DjangoValidationError as error:
        raise serializers.ValidationError(error.messages) from error
    return value


class CredencialesSerializer(serializers.Serializer):
    username = serializers.CharField(
        max_length=35,
        trim_whitespace=True,
        help_text="Máximo 35 caracteres.",
    )
    password = serializers.CharField(
        write_only=True,
        min_length=8,
        help_text=(
            "Mínimo 8 caracteres, una mayúscula, 2 números y un carácter especial."
        ),
        validators=[validar_complejidad_password],
    )


class ParTokensSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()


class RefreshRequestSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class RefreshResponseSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField(required=False)


class MensajeSerializer(serializers.Serializer):
    detail = serializers.CharField()


class JugadorApiSerializer(serializers.ModelSerializer):
    class Meta:
        model = Jugador
        fields = [
            "id",
            "nombre",
            "apellido",
            "dorsal",
            "edad",
            "altura_cm",
            "peso_kg",
            "posicion",
            "pierna_buena",
        ]
        read_only_fields = ["id"]
