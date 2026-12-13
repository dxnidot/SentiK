from django.urls import path
from .views import (
    EmotionSimulationView,
    AnalisisView,
    ClusterSentimentAnalysisView,
)

urlpatterns = [
    path('emotions/simulate/', EmotionSimulationView.as_view(), name='emotion-simulation'),
    path('emotions/analasis/', ClusterSentimentAnalysisView.as_view(), name='emotion-simulation'),
    path('me/analsis', AnalisisView.as_view(), name='Analisis'),
]
