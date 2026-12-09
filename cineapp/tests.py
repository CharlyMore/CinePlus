from datetime import time, timedelta

from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from .models import Pelicula
from .serializers import PeliculaEntradaSerializer


def datos_validos(**cambios):
    datos = {
        'titulo': 'Película de prueba',
        'descripcion': 'Descripción de prueba de la película.',
        'genero': 'accion',
        'director': 'Directora de prueba',
        'duracion': 120,
        'clasificacion': 'ATP',
        'idioma': 'espanol',
        'formato': '2D',
        'precio_entrada': 5000,
        'sala': 'Sala 1',
        'fecha_funcion': (timezone.localdate() + timedelta(days=2)).isoformat(),
        'hora_funcion': '18:00',
    }
    datos.update(cambios)
    return datos


class ValidacionPeliculaTests(TestCase):
    def test_descripcion_es_opcional_y_tiene_maximo_de_mil_caracteres(self):
        sin_descripcion = datos_validos()
        sin_descripcion.pop('descripcion')
        serializer = PeliculaEntradaSerializer(data=sin_descripcion)
        self.assertTrue(serializer.is_valid(), serializer.errors)

        serializer = PeliculaEntradaSerializer(
            data=datos_validos(descripcion='x' * 1001)
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn('descripcion', serializer.errors)

    def test_valida_limites_de_duracion_y_precio(self):
        for duracion, precio in ((60, 2000), (300, 20000)):
            serializer = PeliculaEntradaSerializer(
                data=datos_validos(duracion=duracion, precio_entrada=precio)
            )
            self.assertTrue(serializer.is_valid(), serializer.errors)

        for duracion, precio in ((59, 2000), (301, 2000), (120, 1999), (120, 20001)):
            serializer = PeliculaEntradaSerializer(
                data=datos_validos(duracion=duracion, precio_entrada=precio)
            )
            self.assertFalse(serializer.is_valid())

    def test_rechaza_funciones_con_fecha_pasada(self):
        pelicula = Pelicula(
            **{
                **datos_validos(),
                'fecha_funcion': timezone.localdate() - timedelta(days=1),
                'hora_funcion': time(18, 0),
            }
        )
        with self.assertRaises(ValidationError) as error:
            pelicula.full_clean()
        self.assertIn('fecha_funcion', error.exception.message_dict)

    def test_rechaza_horarios_que_se_superponen_en_la_misma_sala(self):
        fecha = timezone.localdate() + timedelta(days=2)
        Pelicula.objects.create(
            titulo='Primera película',
            descripcion='Descripción de la primera película.',
            genero='accion',
            director='Directora',
            duracion=120,
            clasificacion='ATP',
            idioma='espanol',
            formato='2D',
            precio_entrada=5000,
            sala='Sala 1',
            fecha_funcion=fecha,
            hora_funcion=time(18, 0),
        )
        siguiente = Pelicula(
            **{
                **datos_validos(),
                'fecha_funcion': fecha,
                'hora_funcion': time(19, 59),
            }
        )
        with self.assertRaises(ValidationError) as error:
            siguiente.full_clean()
        self.assertIn('hora_funcion', error.exception.message_dict)

        consecutiva = Pelicula(
            **{
                **datos_validos(),
                'fecha_funcion': fecha,
                'hora_funcion': time(20, 0),
            }
        )
        consecutiva.full_clean()

    def test_permite_registrar_funcion_con_datos_validos(self):
        usuario = get_user_model().objects.create_user(username='cine-test')
        cliente = APIClient()
        cliente.force_authenticate(user=usuario)

        respuesta = cliente.post(
            '/api/peliculas/',
            datos_validos(),
            format='json',
        )

        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        self.assertEqual(respuesta.data['pelicula']['titulo'], 'Película de prueba')

    def test_permite_registrar_funcion_sin_descripcion(self):
        usuario = get_user_model().objects.create_user(username='cine-sin-descripcion')
        cliente = APIClient()
        cliente.force_authenticate(user=usuario)
        datos = datos_validos()
        datos.pop('descripcion')

        respuesta = cliente.post('/api/peliculas/', datos, format='json')

        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        self.assertEqual(respuesta.data['pelicula']['descripcion'], '')

    def test_jwt_autentica_la_api_y_permite_renovar_access(self):
        usuario = get_user_model().objects.create_user(
            username='cine-jwt-test',
            password='CineTest12345!',
        )
        cliente = APIClient()

        respuesta_login = cliente.post(
            '/api/token/',
            {'username': usuario.username, 'password': 'CineTest12345!'},
            format='json',
        )
        self.assertEqual(respuesta_login.status_code, 200, respuesta_login.data)
        self.assertIn('access', respuesta_login.data)
        self.assertIn('refresh', respuesta_login.data)

        cliente.credentials(
            HTTP_AUTHORIZATION='Bearer ' + respuesta_login.data['access']
        )
        respuesta_api = cliente.get('/api/peliculas/')
        self.assertEqual(respuesta_api.status_code, 200, respuesta_api.data)

        respuesta_refresh = cliente.post(
            '/api/token/refresh/',
            {'refresh': respuesta_login.data['refresh']},
            format='json',
        )
        self.assertEqual(respuesta_refresh.status_code, 200, respuesta_refresh.data)
        self.assertIn('access', respuesta_refresh.data)
        cliente.credentials(
            HTTP_AUTHORIZATION='Bearer ' + respuesta_refresh.data['access']
        )

        datos = datos_validos()
        datos.pop('descripcion')
        respuesta_creacion = cliente.post('/api/peliculas/', datos, format='json')
        self.assertEqual(respuesta_creacion.status_code, 201, respuesta_creacion.data)
        pelicula_id = respuesta_creacion.data['pelicula']['id']

        respuesta_detalle = cliente.get(f'/api/peliculas/{pelicula_id}/')
        self.assertEqual(respuesta_detalle.status_code, 200, respuesta_detalle.data)

        datos_actualizados = datos_validos(titulo='Película actualizada')
        respuesta_actualizacion = cliente.put(
            f'/api/peliculas/{pelicula_id}/',
            datos_actualizados,
            format='json',
        )
        self.assertEqual(
            respuesta_actualizacion.status_code,
            200,
            respuesta_actualizacion.data,
        )
        self.assertEqual(
            respuesta_actualizacion.data['titulo'],
            'Película actualizada',
        )

        respuesta_eliminacion = cliente.delete(f'/api/peliculas/{pelicula_id}/')
        self.assertEqual(respuesta_eliminacion.status_code, 204)
        respuesta_eliminada = cliente.get(f'/api/peliculas/{pelicula_id}/')
        self.assertEqual(respuesta_eliminada.status_code, 404)

        cliente_sin_token = APIClient()
        respuesta_sin_token = cliente_sin_token.get('/api/peliculas/')
        self.assertEqual(respuesta_sin_token.status_code, 401)
