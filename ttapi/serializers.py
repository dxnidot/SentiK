from rest_framework import serializers
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from rest_framework.validators import UniqueValidator
from .models import Analisis

class AnalisisSerializer(serializers.ModelSerializer):
    class Meta:
        model = Analisis
        # Aquí definimos los campos manualmente, excluyendo 'id_user'
        fields = ['texto',"tristeza","alegria", "sorpresa", "miedo", "enojo", "repulsion"]  # Pon los campos que quieres incluir

    def create(self, validated_data):
        # Obtener el usuario autenticado desde el contexto
        user = self.context['request'].user

        # Asignar el id_user al usuario autenticado
        validated_data['user_id'] = user.id # El campo id_user será el objeto del usuario, no el id

        # Llamar al método `create` original para guardar el análisis
        return super().create(validated_data)

class RegisterSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(
        required=True,
        validators=[UniqueValidator(queryset=User.objects.all())]
    )
    password = serializers.CharField(
        write_only=True, required=True, validators=[validate_password]
    )
    password2 = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = ('username', 'password', 'password2', 'email', 'first_name', 'last_name')

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({"password": "Las contraseñas no coinciden."})
        return attrs

    def create(self, validated_data):
        user = User.objects.create(
            username=validated_data['username'],
            email=validated_data['email'],
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name']
        )
        user.set_password(validated_data['password'])
        user.save()
        return user
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'first_name', 'last_name')

class UpdateUserSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(
        required=True,
        validators=[UniqueValidator(queryset=User.objects.all())]
    )

    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name')

class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True, validators=[validate_password])

class UserDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'is_staff',
            'is_active',
            'date_joined',
            'last_login',
        )

class SentimentAnalysisSerializer(serializers.Serializer):
    texto = serializers.CharField()
    sentimiento_dominante = serializers.CharField()
    porcentajes = serializers.DictField(child=serializers.FloatField())