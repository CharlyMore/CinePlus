import re
from datetime import datetime, timedelta

from django.core.exceptions import ValidationError
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone

class Pelicula(models.Model):
    titulo = models.CharField(max_length=150)
    descripcion = models.TextField(max_length=1000, blank=True)
    genero = models.CharField(
        max_length=50,
        choices=[
            ('accion', 'Acción'),
            ('aventura', 'Aventura'),
            ('comedia', 'Comedia'),
            ('drama', 'Drama'),
            ('terror', 'Terror'),
            ('ciencia_ficcion', 'Ciencia ficción'),
            ('animacion', 'Animación'),
            ('documental', 'Documental'),
        ],
    )
    director = models.CharField(max_length=100)
    duracion = models.PositiveIntegerField(
        validators=[MinValueValidator(60), MaxValueValidator(300)]
    )
    clasificacion = models.CharField(
        max_length=20,
        choices=[
            ('ATP', 'Apta para todos'),
            ('+7', '+7'),
            ('+13', '+13'),
            ('+16', '+16'),
            ('+18', '+18'),
        ],
    )
    idioma = models.CharField(
        max_length=50,
        choices=[
            ('espanol', 'Español'),
            ('ingles', 'Inglés'),
            ('frances', 'Francés'),
            ('portugues', 'Portugués'),
            ('japones', 'Japones'),
            ('coreano', 'Coreano'),
        ],
    )
    formato = models.CharField(
        max_length=20,
        choices=[
            ('2D', '2D'),
            ('3D', '3D'),
            ('IMAX', 'IMAX'),
        ],
    )
    precio_entrada = models.DecimalField(
        max_digits=10, decimal_places=0,
        validators=[MinValueValidator(2000), MaxValueValidator(20000)]
    )
    sala = models.CharField(max_length=50)
    fecha_funcion = models.DateField()
    hora_funcion = models.TimeField()
    fecha_registro = models.DateField(auto_now_add=True)

    def __str__(self):
        return self.titulo

    def clean(self):
        super().clean()
        errores = {}
        self.titulo = self.titulo.strip() if self.titulo else self.titulo
        self.descripcion = self.descripcion.strip() if self.descripcion else self.descripcion
        self.director = self.director.strip() if self.director else self.director
        self.sala = self.sala.strip() if self.sala else self.sala

        texto_seguro = r"[\w\s.,:;!?()'’&+\-]+"
        if not self.titulo:
            errores['titulo'] = 'El título es obligatorio.'
        elif (
            not any(caracter.isalpha() for caracter in self.titulo)
            or not re.fullmatch(texto_seguro, self.titulo, flags=re.UNICODE)
        ):
            errores['titulo'] = 'El título debe contener letras y no puede incluir etiquetas ni símbolos no permitidos.'
        if not self.director:
            errores['director'] = 'El director es obligatorio.'
        elif (
            not any(caracter.isalpha() for caracter in self.director)
            or not re.fullmatch(texto_seguro, self.director, flags=re.UNICODE)
        ):
            errores['director'] = 'El director debe contener letras y no puede incluir etiquetas ni símbolos no permitidos.'
        if not self.sala:
            errores['sala'] = 'La sala es obligatoria.'
        elif not re.fullmatch(r'[\w -]+', self.sala, flags=re.UNICODE):
            errores['sala'] = 'La sala solo puede contener letras, números, espacios y guiones.'

        hoy = timezone.localdate()
        if self.fecha_funcion:
            if self.fecha_funcion < hoy:
                errores['fecha_funcion'] = 'La función no puede estar programada en una fecha pasada.'
            elif self.fecha_funcion == hoy and self.hora_funcion:
                hora_actual = timezone.localtime().time().replace(second=0, microsecond=0)
                if self.hora_funcion <= hora_actual:
                    errores['hora_funcion'] = 'La hora de la función debe ser posterior a la hora actual.'

        if (
            self.sala
            and self.fecha_funcion
            and self.hora_funcion
            and self.duracion
            and self.duracion >= 1
        ):
            zona = timezone.get_current_timezone()
            inicio = timezone.make_aware(
                datetime.combine(self.fecha_funcion, self.hora_funcion),
                zona,
            )
            fin = inicio + timedelta(minutes=self.duracion)
            funciones_sala = Pelicula.objects.filter(
                sala__iexact=self.sala.strip(),
                fecha_funcion__range=(
                    self.fecha_funcion - timedelta(days=1),
                    self.fecha_funcion + timedelta(days=1),
                ),
            )
            if self.pk:
                funciones_sala = funciones_sala.exclude(pk=self.pk)

            for funcion in funciones_sala:
                otro_inicio = timezone.make_aware(
                    datetime.combine(funcion.fecha_funcion, funcion.hora_funcion),
                    zona,
                )
                otro_fin = otro_inicio + timedelta(minutes=funcion.duracion)
                if inicio < otro_fin and fin > otro_inicio:
                    errores['hora_funcion'] = (
                        'Esta función se superpone con otra película programada en la misma sala.'
                    )
                    break

        if errores:
            raise ValidationError(errores)
