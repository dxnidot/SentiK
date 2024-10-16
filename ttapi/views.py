from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.models import User
from .serializers import UserSerializer, UpdateUserSerializer, ChangePasswordSerializer
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.hashers import check_password
from rest_framework.permissions import AllowAny
import random

# Endpoint para obtener información del usuario autenticado
class UserDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response({
            'data': serializer.data,
            'message': 'Usuario autenticado',
            'code': status.HTTP_200_OK
        })

# Endpoint para actualizar el usuario autenticado (sin cambiar la contraseña)
class UpdateUserView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request):
        user = request.user
        serializer = UpdateUserSerializer(user, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({
                'data': serializer.data,
                'message': 'Usuario actualizado correctamente',
                'code': status.HTTP_200_OK
            })
        return Response({
            'error': serializer.errors,
            'message': 'Error en la actualización',
            'code': status.HTTP_400_BAD_REQUEST
        })

# Endpoint para eliminar el usuario autenticado
class DeleteUserView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request):
        user = request.user
        user.delete()
        return Response({
            'message': 'Usuario eliminado correctamente',
            'code': status.HTTP_204_NO_CONTENT
        })

# Endpoint para cambiar la contraseña del usuario autenticado
class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        serializer = ChangePasswordSerializer(data=request.data)

        if serializer.is_valid():
            if not check_password(serializer.validated_data['old_password'], user.password):
                return Response({
                    'error': 'La contraseña actual es incorrecta',
                    'message': 'Error al cambiar la contraseña',
                    'code': status.HTTP_400_BAD_REQUEST
                })

            user.set_password(serializer.validated_data['new_password'])
            user.save()
            return Response({
                'message': 'Contraseña cambiada correctamente',
                'code': status.HTTP_200_OK
            })

        return Response({
            'error': serializer.errors,
            'message': 'Error en la validación',
            'code': status.HTTP_400_BAD_REQUEST
        })
class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({
                'data': serializer.data,
                'message': 'Registro exitoso',
                'code': status.HTTP_201_CREATED
            }, status=status.HTTP_201_CREATED)
        return Response({
            'error': serializer.errors,
            'message': 'Error en el registro',
            'code': status.HTTP_400_BAD_REQUEST
        }, status=status.HTTP_400_BAD_REQUEST)

# Vista para obtener el token JWT
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        # Custom claims here
        token['username'] = user.username
        return token

class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


class EmotionSimulationView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        texto = request.data.get('texto', '')

        if not texto:
            return Response({
                'error': 'No se proporcionó texto',
                'message': 'Debe enviar el campo "texto"',
                'code': status.HTTP_400_BAD_REQUEST
            }, status=status.HTTP_400_BAD_REQUEST)

        # Generar valores aleatorios para las emociones
        emociones = {
            'Texto': texto,
            'Tristeza': round(random.uniform(0, 1), 2),
            'Felicidad': round(random.uniform(0, 1), 2),
            'Sorpresa': round(random.uniform(0, 1), 2),
            'Miedo': round(random.uniform(0, 1), 2),
            'Ira': round(random.uniform(0, 1), 2),
        }

        return Response({
            'data': emociones,
            'message': 'Simulación de emociones generada',
            'code': status.HTTP_200_OK
        }, status=status.HTTP_200_OK)
