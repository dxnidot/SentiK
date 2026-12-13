from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
import random

from .serializers import AnalisisSerializer
from .models import Analisis
from .engines.clustering import analizar_sentimientos, AnalisisClusteringError


class ClusterSentimentAnalysisView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        # Obtener los textos de la solicitud
        textos = request.data.get('textos', [])
        if not textos or not isinstance(textos, list):
            return Response({
                'error': 'No se proporcionaron textos válidos.',
                'message': 'Debe enviar un campo "textos" con una lista de frases.',
                'code': status.HTTP_400_BAD_REQUEST
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            resultado = analizar_sentimientos(textos)
            return Response({
                "clusters": resultado["clusters"],
                "palabras": resultado["palabras"],
                "message": f"Clustering realizado con éxito usando {resultado['k']} clusters.",
                "code": status.HTTP_200_OK
            }, status=status.HTTP_200_OK)

        except AnalisisClusteringError as e:
            return Response({
                'error': str(e),
                'message': e.message,
                'code': status.HTTP_400_BAD_REQUEST
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            return Response({
                'error': str(e),
                'message': 'Error al realizar el análisis de clustering.',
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
