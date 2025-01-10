from django.contrib import admin
from django.urls import path
from .views import (
    RegisterView,
    CustomTokenObtainPairView,
    UserDetailView,
    UpdateUserView,
    DeleteUserView,
    ChangePasswordView,
    EmotionSimulationView,
    MeView,
    AnalisisView,
    SentimentAnalysisView,
    ClusterSentimentAnalysisView
)

urlpatterns = [
    # Endpoint para registrar un nuevo usuario
    path('register/', RegisterView.as_view(), name='register'),

    # Endpoint para iniciar sesión y obtener el token JWT
    path('login/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),

    # Endpoint para obtener los detalles del usuario autenticado
    path('user/', UserDetailView.as_view(), name='user-detail'),

    # Endpoint para actualizar el usuario autenticado (sin cambiar la contraseña)
    path('user/update/', UpdateUserView.as_view(), name='user-update'),

    # Endpoint para eliminar el usuario autenticado
    path('user/delete/', DeleteUserView.as_view(), name='user-delete'),

    # Endpoint para cambiar la contraseña del usuario autenticado
    path('user/change-password/', ChangePasswordView.as_view(), name='change-password'),
    path('emotions/simulate/', EmotionSimulationView.as_view(), name='emotion-simulation'),
    path('emotions/analasis/', ClusterSentimentAnalysisView.as_view(), name='emotion-simulation'),
    path('me/', MeView.as_view(), name='me'),  # Agregar la ruta
    path('me/analsis', AnalisisView.as_view(), name='Analisis'),  # Agregar la ruta
    path('sentiment-analysis/', SentimentAnalysisView.as_view(), name='sentiment-analysis'),
]
