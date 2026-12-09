from django.urls import path
from . import views
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView


urlpatterns = [
    #Login y Sesion Web
    path("", views.login_pagina, name="login_pagina"),
    path("web/login/", views.login_web, name="login_web"),
    path("web/logout/", views.cerrar_sesion, name="cerrar_sesion"),
    #Pagina de la aplicacion
    path('inicio/', views.inicio, name='inicio'),
    path('crear/', views.crear_pelicula, name='crear_pelicula'),
    path('catalogo/', views.catalogo, name='catalogo'),
    path('ver/<int:pelicula_id>/', views.ver_pelicula, name='ver_pelicula'),
    path('editar/<int:pelicula_id>/', views.editar_pelicula, name='editar_pelicula'),
    path('eliminar/<int:pelicula_id>/', views.eliminar_pelicula, name='eliminar_pelicula'),
    path('confirmacion/<int:pelicula_id>/', views.confirmacion_pelicula, name='confirmacion_pelicula'),
    # API REST - Películas y funciones
    path('api/peliculas/', views.PeliculasAPIView.as_view(), name='api_peliculas'),
    path('api/peliculas/<int:pelicula_id>/', views.PeliculaDetalleAPIView.as_view(), name='api_pelicula_detalle'),
    #JWT - Generar y renovar tokens
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]