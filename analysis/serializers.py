from rest_framework import serializers
from .models import Analisis


class AnalisisSerializer(serializers.ModelSerializer):
    class Meta:
        model = Analisis
        # Aquí definimos los campos manualmente, excluyendo 'id_user'
        fields = ['texto', "tristeza", "alegria", "sorpresa", "miedo", "enojo", "repulsion"]

    def create(self, validated_data):
        # Obtener el usuario autenticado desde el contexto
        user = self.context['request'].user

        # Asignar el id_user al usuario autenticado
        validated_data['user_id'] = user.id  # El campo id_user será el objeto del usuario, no el id

        # Llamar al método `create` original para guardar el análisis
        return super().create(validated_data)


class SentimentAnalysisSerializer(serializers.Serializer):
    texto = serializers.CharField()
    sentimiento_dominante = serializers.CharField()
    porcentajes = serializers.DictField(child=serializers.FloatField())
