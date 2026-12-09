from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from .models import Pelicula


class PeliculaEntradaSerializer(serializers.Serializer):
    titulo = serializers.RegexField(
        r"^[\w\s.,:;!?()'’&+\-]+$",
        max_length=150,
        error_messages={
            "invalid": "Ingresa un título válido, sin etiquetas ni símbolos no permitidos.",
        },
    )
    descripcion = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True,
        error_messages={
            "max_length": "La descripción no puede superar los 1.000 caracteres.",
        },
    )
    genero = serializers.ChoiceField(choices=Pelicula._meta.get_field("genero").choices)
    director = serializers.RegexField(
        r"^[\w\s.,:;!?()'’&+\-]+$",
        max_length=100,
        error_messages={
            "invalid": "Ingresa un nombre de director válido, sin etiquetas ni símbolos no permitidos.",
        },
    )
    duracion = serializers.IntegerField(
        min_value=60,
        max_value=300,
        error_messages={
            "min_value": "La duración mínima es de 60 minutos.",
            "max_value": "La duración máxima es de 300 minutos.",
        },
    )
    clasificacion = serializers.ChoiceField(choices=Pelicula._meta.get_field("clasificacion").choices)
    idioma = serializers.ChoiceField(choices=Pelicula._meta.get_field("idioma").choices)
    formato = serializers.ChoiceField(choices=Pelicula._meta.get_field("formato").choices)
    precio_entrada = serializers.DecimalField(
        max_digits=10,
        decimal_places=0,
        min_value=Decimal("2000"),
        max_value=Decimal("20000"),
        coerce_to_string=False,
        error_messages={
            "min_value": "El precio de entrada mínimo es $2.000 CLP.",
            "max_value": "El precio de entrada máximo es $20.000 CLP.",
        },
    )
    sala = serializers.RegexField(
        r"^[\w -]+$",
        max_length=50,
        error_messages={
            "invalid": "La sala solo puede contener letras, números, espacios y guiones.",
        },
    )
    fecha_funcion = serializers.DateField()
    hora_funcion = serializers.TimeField()


class PeliculaRespuestaSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    titulo = serializers.CharField()
    descripcion = serializers.CharField()
    genero = serializers.CharField()
    director = serializers.CharField()
    duracion = serializers.IntegerField()
    clasificacion = serializers.CharField()
    idioma = serializers.CharField()
    formato = serializers.CharField()
    precio_entrada = serializers.CharField()
    sala = serializers.CharField()
    fecha_funcion = serializers.DateField()
    hora_funcion = serializers.TimeField()
    fecha_registro = serializers.DateField()


class PeliculaCreadoRespuestaSerializer(serializers.Serializer):
    mensaje = serializers.CharField()
    pelicula = PeliculaRespuestaSerializer()


class PeliculaActualizadoRespuestaSerializer(PeliculaRespuestaSerializer):
    mensaje = serializers.CharField()


class ErrorRespuestaSerializer(serializers.Serializer):
    error = serializers.CharField()
    detalles = serializers.DictField(
        child=serializers.ListField(child=serializers.CharField()),
        required=False,
    )
