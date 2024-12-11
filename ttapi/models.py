from django.db import models
from django.contrib.auth.models import User

class Analisis(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    texto = models.TextField()
    tristeza = models.FloatField()
    felicidad = models.FloatField()
    sorpresa = models.FloatField()
    miedo = models.FloatField()
    ira = models.FloatField()

    def __str__(self):
        return f"Análisis de {self.id_user.username} - {self.texto[:20]}"
