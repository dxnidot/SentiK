from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.models import User
from .serializers import UserSerializer, UpdateUserSerializer, ChangePasswordSerializer, AnalisisSerializer
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.hashers import check_password
from rest_framework.permissions import AllowAny
import random
from .serializers import RegisterSerializer, AnalisisSerializer, SentimentAnalysisSerializer  # Importa el RegisterSerializer
from rest_framework import viewsets
from .models import Analisis
from .kmeans import centroidesCSV, analizarSentimiento

class SentimentAnalysisView(APIView):
    permission_classes = [AllowAny]
    # Define el archivo CSV con los centroides (ajusta la ruta si es necesario)
    archivo_csv = "ttapi/Lexicon.csv"

    def post(self, request, *args, **kwargs):
        # Obtener el texto del cuerpo de la solicitud
        texto = request.data.get('texto', '').strip()

        if not texto:
            return Response({
                'error': 'No se proporcionó texto',
                'message': 'Debe enviar el campo "texto"',
                'code': status.HTTP_400_BAD_REQUEST
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            # Cargar los centroides desde el archivo CSV
            centroides = centroidesCSV(self.archivo_csv)

            # Realizar el análisis de sentimiento
            sentimiento_dominante, porcentajes = analizarSentimiento(texto, centroides)

            # Preparar la respuesta para el serializador
            resultado = {
                'texto': texto,
                'sentimiento_dominante': sentimiento_dominante,
                'porcentajes': porcentajes
            }

            # Validar y serializar la respuesta
            serializer = SentimentAnalysisSerializer(data=resultado)
            if serializer.is_valid():
                return Response({
                    'data': serializer.data,
                    'message': 'Análisis de sentimiento realizado exitosamente',
                    'code': status.HTTP_200_OK
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    'error': serializer.errors,
                    'message': 'Error al serializar los resultados del análisis',
                    'code': status.HTTP_500_INTERNAL_SERVER_ERROR
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        except Exception as e:
            return Response({
                'error': str(e),
                'message': 'Error al realizar el análisis de sentimiento',
                'code': status.HTTP_500_INTERNAL_SERVER_ERROR
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AnalisisView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        # Obtener el usuario autenticado desde el token
        user = request.user

        # Filtrar los análisis pertenecientes al usuario autenticado
        analisis = Analisis.objects.filter(user=user)

        # Serializar los resultados
        serializer = AnalisisSerializer(analisis, many=True)

        return Response({
            'data': serializer.data,
            'message': 'Lista de análisis',
            'code': status.HTTP_200_OK
        })

    def post(self, request, *args, **kwargs):
        # Pasar el contexto de la solicitud al serializer
        serializer = AnalisisSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response({
                'data': serializer.data,
                'message': 'Análisis creado exitosamente',
                'code': status.HTTP_201_CREATED
            })
        return Response({
            'error': serializer.errors,
            'message': 'Error al crear análisis',
            'code': status.HTTP_400_BAD_REQUEST
        })

    def put(self, request, *args, **kwargs):
        # Obtener el usuario autenticado desde el token
        user = request.user

        # Obtener el análisis que se quiere actualizar
        analisis = Analisis.objects.get(id=kwargs['pk'])

        # Verificar que el análisis pertenece al usuario autenticado
        if analisis.user != user:
            return Response({
                'message': 'No tienes permiso para modificar este análisis',
                'code': status.HTTP_403_FORBIDDEN
            })

        # Actualizar el análisis
        serializer = AnalisisSerializer(analisis, data=request.data)

        if serializer.is_valid():
            serializer.save()
            return Response({
                'data': serializer.data,
                'message': 'Análisis actualizado correctamente',
                'code': status.HTTP_200_OK
            })
        return Response({
            'error': serializer.errors,
            'message': 'Error al actualizar análisis',
            'code': status.HTTP_400_BAD_REQUEST
        })

    def delete(self, request, *args, **kwargs):
        # Obtener el usuario autenticado desde el token
        user = request.user

        # Obtener el análisis que se quiere eliminar
        analisis = Analisis.objects.get(id=kwargs['pk'])

        # Verificar que el análisis pertenece al usuario autenticado
        if analisis.user != user:
            return Response({
                'message': 'No tienes permiso para eliminar este análisis',
                'code': status.HTTP_403_FORBIDDEN
            })

        # Eliminar el análisis
        analisis.delete()
        return Response({
            'message': 'Análisis eliminado correctamente',
            'code': status.HTTP_204_NO_CONTENT
        })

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
                }, status=status.HTTP_400_BAD_REQUEST)  # Aquí se establece el código 400 en el Response

            user.set_password(serializer.validated_data['new_password'])
            user.save()
            return Response({
                'message': 'Contraseña cambiada correctamente',
                'code': status.HTTP_200_OK
            }, status=status.HTTP_200_OK)  # Aquí se establece el código 200 en el Response

        return Response({
            'error': serializer.errors,
            'message': 'Error en la validación',
            'code': status.HTTP_400_BAD_REQUEST
        }, status=status.HTTP_400_BAD_REQUEST)  # Se asegura que el código 400 se envíe correctamente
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
            'texto': texto,
            'tristeza': round(random.uniform(0, 1), 2),
            'alegria': round(random.uniform(0, 1), 2),
            'sorpresa': round(random.uniform(0, 1), 2),
            'miedo': round(random.uniform(0, 1), 2),
            'enojo': round(random.uniform(0, 1), 2),
            'repulsion': round(random.uniform(0, 1), 2),
        }

        return Response({
            'data': emociones,
            'message': 'Simulación de emociones generada',
            'code': status.HTTP_200_OK
        }, status=status.HTTP_200_OK)
from .serializers import UserDetailSerializer

class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        user = request.user
        serializer = UserDetailSerializer(user)
        return Response(serializer.data, status=status.HTTP_200_OK)

