"""
Pruebas minimas de los endpoints que no requieren base de datos.

kmeans_custom no es determinista (sin semilla fija en produccion), asi
que la semilla de numpy solo se fija aqui, para la prueba, no en el
codigo de produccion.
"""
import json

import numpy as np
from django.test import Client

TEXTOS = [
    "estoy muy feliz hoy",
    "que tristeza tan grande",
    "esto me da mucho miedo",
]


def test_cluster_sentiment_analysis_returns_200_with_clusters():
    client = Client()
    np.random.seed(42)
    resp = client.post(
        "/emotions/analasis/",
        data=json.dumps({"textos": TEXTOS}),
        content_type="application/json",
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 200
    assert "clusters" in body and len(body["clusters"]) > 0
    assert len(body["palabras"]) == len(TEXTOS)


def test_cluster_sentiment_analysis_without_textos_returns_400():
    client = Client()
    resp = client.post(
        "/emotions/analasis/",
        data=json.dumps({}),
        content_type="application/json",
    )
    assert resp.status_code == 400


def test_cluster_sentiment_analysis_is_deterministic_with_fixed_seed():
    client = Client()
    payload = json.dumps({"textos": TEXTOS})

    np.random.seed(123)
    first = client.post(
        "/emotions/analasis/", data=payload, content_type="application/json"
    ).json()

    np.random.seed(123)
    second = client.post(
        "/emotions/analasis/", data=payload, content_type="application/json"
    ).json()

    assert first == second


def test_emotion_simulation_returns_200_with_expected_fields():
    client = Client()
    resp = client.post(
        "/emotions/simulate/",
        data=json.dumps({"texto": "cualquier cosa"}),
        content_type="application/json",
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    for campo in ("tristeza", "alegria", "sorpresa", "miedo", "enojo", "repulsion"):
        assert campo in data


def test_protected_endpoint_without_token_returns_401():
    client = Client()
    resp = client.get("/me/")
    assert resp.status_code == 401
