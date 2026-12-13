"""
Verifica que el throttling de DRF este activo en los endpoints publicos.

DRF fija AnonRateThrottle.THROTTLE_RATES como atributo de clase al
importar rest_framework.throttling, asi que @override_settings no
alcanza (ya quedo fijado antes de la prueba) -- se parchea el dict
directamente, que es el mismo objeto que lee get_rate() en cada
peticion.
"""
import json

from django.core.cache import cache
from django.test import Client
from rest_framework.throttling import AnonRateThrottle


def test_anon_requests_get_throttled_after_limit(monkeypatch):
    monkeypatch.setitem(AnonRateThrottle.THROTTLE_RATES, 'anon', '2/min')
    cache.clear()
    client = Client()
    payload = json.dumps({'texto': 'hola'})

    for _ in range(2):
        resp = client.post(
            '/emotions/simulate/', data=payload, content_type='application/json'
        )
        assert resp.status_code == 200

    resp = client.post(
        '/emotions/simulate/', data=payload, content_type='application/json'
    )
    assert resp.status_code == 429
    cache.clear()
