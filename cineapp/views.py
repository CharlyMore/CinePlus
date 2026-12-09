from functools import wraps
import json
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth import authenticate
from django.views.decorators.http import require_POST
from django.utils import timezone

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.authentication import BaseAuthentication, SessionAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import IsAuthenticated

from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken
from drf_spectacular.utils import extend_schema, OpenApiExample, OpenApiResponse

from .models import Pelicula
from .serializers import (
    ErrorRespuestaSerializer,
    PeliculaActualizadoRespuestaSerializer,
    PeliculaCreadoRespuestaSerializer,
    PeliculaEntradaSerializer,
    PeliculaRespuestaSerializer,
)

def sesion_web_requerida(vista):
    """
    Comprueba que exista una sesión web válida.
    Renueva el Access Token cuando expira.
    """

    @wraps(vista)
    def funcion(request, *args, **kwargs):

        access = request.session.get("access")
        refresh = request.session.get("refresh")

        if not access or not refresh:
            request.session.flush()
            return redirect("/")

        try:
            AccessToken(access)

        except TokenError:
            try:
                serializer = TokenRefreshSerializer(data={"refresh": refresh})
                serializer.is_valid(raise_exception=True)

                nuevos_tokens = serializer.validated_data

                request.session["access"] = nuevos_tokens["access"]

                if "refresh" in nuevos_tokens:
                    request.session["refresh"] = nuevos_tokens["refresh"]

            except Exception:
                request.session.flush()
                return redirect("/")

        return vista(request, *args, **kwargs)

    return funcion

class SessionJWTAuthentication(BaseAuthentication):
    """
    Permite que las API REST utilicen el JWT almacenado
    en la sesión Django cuando no reciben un Bearer Token.

    También renueva automáticamente el Access Token.
    """

    def authenticate(self, request):

        access = request.session.get("access")
        refresh = request.session.get("refresh")

        # Si no hay sesión JWT, permite continuar con
        # el siguiente método de autenticación.
        if not access and not refresh:
            return None

        if not access or not refresh:
            request.session.flush()
            raise AuthenticationFailed("Sesión expirada. Inicia sesión nuevamente.")

        # Exigir CSRF cuando se utiliza autenticación por sesión.
        SessionAuthentication().enforce_csrf(request)

        jwt_auth = JWTAuthentication()

        try:
            validated_token = jwt_auth.get_validated_token(access)

        except (TokenError, InvalidToken):
            # Access vencido: intentar renovar con Refresh.
            try:
                serializer = TokenRefreshSerializer(data={"refresh": refresh})
                serializer.is_valid(raise_exception=True)

                nuevos_tokens = serializer.validated_data

                request.session["access"] = nuevos_tokens["access"]

                if "refresh" in nuevos_tokens:
                    request.session["refresh"] = nuevos_tokens["refresh"]

                validated_token = jwt_auth.get_validated_token(
                    request.session["access"]
                )

            except Exception:
                request.session.flush()
                raise AuthenticationFailed(
                    "Tu sesión ha expirado. Inicia sesión nuevamente."
                )

        try:
            usuario = jwt_auth.get_user(validated_token)

            if not usuario.is_active:
                request.session.flush()
                raise AuthenticationFailed("Usuario desactivado.")

        except AuthenticationFailed:
            request.session.flush()
            raise

        return (usuario, validated_token)

def login_pagina(request):

    if request.session.get("access") and request.session.get("refresh"):
        return redirect("/inicio/")

    return render(request, "cineapp/login.html")

@require_POST
def login_web(request):

    try:
        datos = json.loads(request.body)

        username = datos.get("username")
        password = datos.get("password")

        if not username or not password:
            return JsonResponse(
                {"error": "Debes ingresar usuario y contraseña"}, status=400
            )
        if len(username) > 20 or len(password) > 20:
            return JsonResponse(
                {"error": "El usuario y la contraseña admiten hasta 20 caracteres."},
                status=400)


        usuario = authenticate(request, username=username, password=password)

        if usuario is None:
            return JsonResponse(
                {"error": "Usuario o contraseña incorrectos"}, status=401
            )

        if not usuario.is_active:
            return JsonResponse({"error": "La cuenta está desactivada"}, status=403)

        # Generar JWT.
        refresh = RefreshToken.for_user(usuario)

        access_token = str(refresh.access_token)
        refresh_token = str(refresh)

        # Crear una nueva sesión Django.
        request.session.flush()

        request.session["access"] = access_token
        request.session["refresh"] = refresh_token
        request.session["usuario"] = usuario.username

        # Expiración de sesión: 30 minutos.
        request.session.set_expiry(1800)

        return JsonResponse(
            {"mensaje": "Inicio de sesión correcto", "usuario": usuario.username}
        )

    except json.JSONDecodeError:
        return JsonResponse({"error": "Solicitud JSON inválida"}, status=400)

@require_POST
def cerrar_sesion(request):

    refresh = request.session.get("refresh")

    if refresh:
        try:
            token = RefreshToken(refresh)
            token.blacklist()

        except TokenError:
            pass

    # Destruir la sesión Django.
    request.session.flush()

    return JsonResponse({"mensaje": "Sesión cerrada correctamente"})

@sesion_web_requerida
def inicio(request):
    return render(request, 'cineapp/inicio.html')

@sesion_web_requerida
def crear_pelicula(request):
    hoy = timezone.localdate()
    return render(
        request,
        'cineapp/crear.html',
        {'fecha_actual': hoy.isoformat()}
    )

@sesion_web_requerida
def catalogo(request):
    return render(request, 'cineapp/catalogo.html')

@sesion_web_requerida
def ver_pelicula(request, pelicula_id):
    return render(request, 'cineapp/ver.html', {'pelicula_id': pelicula_id})

@sesion_web_requerida
def editar_pelicula(request, pelicula_id):
    return render(
        request,
        'cineapp/editar.html',
        {
            'pelicula_id': pelicula_id,
            'fecha_minima': timezone.localdate().isoformat(),
        },
    )

@sesion_web_requerida
def eliminar_pelicula(request, pelicula_id):
    return render(request, 'cineapp/eliminar.html', {'pelicula_id': pelicula_id})

@sesion_web_requerida
def confirmacion_pelicula(request, pelicula_id):
    return render(request, 'cineapp/confirmacion.html', {'pelicula_id': pelicula_id})


def _datos_pelicula(pelicula):
    return {
        'id': pelicula.id,
        'titulo': pelicula.titulo,
        'descripcion': pelicula.descripcion,
        'genero': pelicula.genero,
        'director': pelicula.director,
        'duracion': pelicula.duracion,
        'clasificacion': pelicula.clasificacion,
        'idioma': pelicula.idioma,
        'formato': pelicula.formato,
        'precio_entrada': str(pelicula.precio_entrada),
        'sala': pelicula.sala,
        'fecha_funcion': pelicula.fecha_funcion,
        'hora_funcion': pelicula.hora_funcion,
        'fecha_registro': pelicula.fecha_registro,
    }


class PeliculasAPIView(APIView):
    authentication_classes = [JWTAuthentication, SessionJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Películas"],
        summary="Listar películas",
        description="Devuelve todas las películas y funciones registradas.",
        responses={200: PeliculaRespuestaSerializer(many=True)},
    )
    def get(self, request):
        peliculas = Pelicula.objects.all().order_by('fecha_funcion', 'hora_funcion')
        return Response([_datos_pelicula(pelicula) for pelicula in peliculas])

    @extend_schema(
        tags=["Películas"],
        summary="Registrar una película y función",
        request=PeliculaEntradaSerializer,
        responses={201: PeliculaCreadoRespuestaSerializer, 400: ErrorRespuestaSerializer},
    )
    def post(self, request):
        serializer = PeliculaEntradaSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'error': 'Los datos de la película o función no son válidos.',
                'detalles': serializer.errors,
            }, status=status.HTTP_400_BAD_REQUEST)

        pelicula = Pelicula(**serializer.validated_data)
        try:
            pelicula.full_clean()
        except ValidationError as error:
            return Response({
                'error': ' '.join(error.messages),
                'detalles': error.message_dict,
            }, status=status.HTTP_400_BAD_REQUEST)
        pelicula.save()
        return Response({
            'mensaje': 'Película y función creadas correctamente',
            'pelicula': _datos_pelicula(pelicula),
        }, status=status.HTTP_201_CREATED)


class PeliculaDetalleAPIView(APIView):
    authentication_classes = [JWTAuthentication, SessionJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Películas"],
        summary="Consultar una película",
        responses={200: PeliculaRespuestaSerializer, 404: OpenApiResponse(description="No existe la película.")},
    )
    def get(self, request, pelicula_id):
        pelicula = get_object_or_404(Pelicula, id=pelicula_id)
        return Response(_datos_pelicula(pelicula))

    @extend_schema(
        tags=["Películas"],
        summary="Eliminar una película",
        responses={204: OpenApiResponse(description="Película eliminada.")},
    )
    def delete(self, request, pelicula_id):
        pelicula = get_object_or_404(Pelicula, id=pelicula_id)
        pelicula.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(
        tags=["Películas"],
        summary="Actualizar una película",
        request=PeliculaEntradaSerializer,
        responses={200: PeliculaActualizadoRespuestaSerializer, 400: ErrorRespuestaSerializer},
    )
    def put(self, request, pelicula_id):
        pelicula = get_object_or_404(Pelicula, id=pelicula_id)
        serializer = PeliculaEntradaSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'error': 'Los datos de la película o función no son válidos.',
                'detalles': serializer.errors,
            }, status=status.HTTP_400_BAD_REQUEST)
        for campo, valor in serializer.validated_data.items():
            setattr(pelicula, campo, valor)
        try:
            pelicula.full_clean()
        except ValidationError as error:
            return Response({
                'error': ' '.join(error.messages),
                'detalles': error.message_dict
            }, status=status.HTTP_400_BAD_REQUEST)
        pelicula.save()
        return Response({
            'mensaje': 'Película y función actualizadas correctamente',
            **_datos_pelicula(pelicula),
        }, status=status.HTTP_200_OK)
