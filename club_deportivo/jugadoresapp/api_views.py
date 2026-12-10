from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.parsers import JSONParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema

from .api_serializers import JugadorApiSerializer
from .forms import CAMPOS, JugadorCrearForm, JugadorEditarForm
from .jwt_auth import SessionJWTAuthentication
from .models import Jugador


def serializar(jugador):
    datos = {campo: getattr(jugador, campo) for campo in CAMPOS}
    datos["id"] = jugador.pk
    datos["peso_kg"] = str(jugador.peso_kg)
    return datos


def validar_y_guardar(datos, instance=None):
    if not isinstance(datos, dict):
        return None, Response(
            {"error": "Se requiere un objeto JSON."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if set(datos) - set(CAMPOS):
        return None, Response(
            {"error": "Hay campos desconocidos."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if any(isinstance(value, (bool, list, dict)) for value in datos.values()):
        return None, Response(
            {"error": "Tipos de datos inválidos."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    form = (
        JugadorEditarForm(datos, instance=instance)
        if instance
        else JugadorCrearForm(datos)
    )
    if not form.is_valid():
        return None, Response(
            {"errors": form.errors.get_json_data()},
            status=status.HTTP_400_BAD_REQUEST,
        )
    try:
        with transaction.atomic():
            return form.save(), None
    except IntegrityError:
        return None, Response(
            {"error": "El dorsal ya está en uso."},
            status=status.HTTP_400_BAD_REQUEST,
        )


class ApiJugadorBaseView(APIView):
    """Las vistas REST requieren un Access Token JWT vigente."""

    authentication_classes = [SessionJWTAuthentication]
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]


class JugadoresView(ApiJugadorBaseView):
    """GET lista y POST crea jugadores."""

    @swagger_auto_schema(
        operation_summary="Listar jugadores",
        operation_description="Devuelve el plantel guardado en la base de datos.",
        responses={
            200: JugadorApiSerializer(many=True),
            401: openapi.Response("Access Token ausente, inválido o vencido"),
        },
        security=[{"Bearer": []}],
        tags=["Jugadores"],
    )
    def get(self, request):
        jugadores = Jugador.objects.all()
        return Response(
            [serializar(jugador) for jugador in jugadores],
            status=status.HTTP_200_OK,
        )

    @swagger_auto_schema(
        operation_summary="Crear jugador",
        operation_description="Valida y guarda un jugador nuevo.",
        request_body=JugadorApiSerializer,
        responses={
            201: JugadorApiSerializer,
            400: openapi.Response("Datos inválidos"),
            401: openapi.Response("Access Token ausente, inválido o vencido"),
        },
        security=[{"Bearer": []}],
        tags=["Jugadores"],
    )
    def post(self, request):
        jugador, error = validar_y_guardar(request.data)
        if error:
            return error
        response = Response(
            serializar(jugador), status=status.HTTP_201_CREATED
        )
        response["Location"] = f"/api/jugadores/{jugador.pk}/"
        return response


class JugadorDetalleView(ApiJugadorBaseView):
    """GET consulta, PUT actualiza y DELETE elimina por ID."""

    @swagger_auto_schema(
        operation_summary="Consultar jugador por ID",
        responses={
            200: JugadorApiSerializer,
            401: openapi.Response("Access Token ausente, inválido o vencido"),
            404: openapi.Response("Jugador no encontrado"),
        },
        security=[{"Bearer": []}],
        tags=["Jugadores"],
    )
    def get(self, request, pk):
        jugador = get_object_or_404(Jugador, pk=pk)
        return Response(serializar(jugador), status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_summary="Actualizar jugador por ID",
        operation_description="PUT reemplaza todos los campos del jugador.",
        request_body=JugadorApiSerializer,
        responses={
            200: JugadorApiSerializer,
            400: openapi.Response("Datos inválidos"),
            401: openapi.Response("Access Token ausente, inválido o vencido"),
            404: openapi.Response("Jugador no encontrado"),
        },
        security=[{"Bearer": []}],
        tags=["Jugadores"],
    )
    def put(self, request, pk):
        jugador = get_object_or_404(Jugador, pk=pk)
        actualizado, error = validar_y_guardar(request.data, instance=jugador)
        if error:
            return error
        return Response(serializar(actualizado), status=status.HTTP_200_OK)

    @swagger_auto_schema(
        operation_summary="Eliminar jugador por ID",
        responses={
            204: openapi.Response("Jugador eliminado"),
            401: openapi.Response("Access Token ausente, inválido o vencido"),
            404: openapi.Response("Jugador no encontrado"),
        },
        security=[{"Bearer": []}],
        tags=["Jugadores"],
    )
    def delete(self, request, pk):
        jugador = get_object_or_404(Jugador, pk=pk)
        jugador.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
