"""Pruebas de registro e inicio de sesion, con BD SQLite solo para tests."""
import json

import pytest
from django.test import Client

CREDENCIALES = {
    "username": "usuario_prueba",
    "email": "usuario_prueba@example.com",
    "password": "ContraseñaSegura123",
    "password2": "ContraseñaSegura123",
    "first_name": "Usuario",
    "last_name": "Prueba",
}


@pytest.mark.django_db
def test_register_creates_user_and_returns_201():
    client = Client()
    resp = client.post(
        "/register/", data=json.dumps(CREDENCIALES), content_type="application/json"
    )
    assert resp.status_code == 201
    assert resp.json()["data"]["username"] == CREDENCIALES["username"]


@pytest.mark.django_db
def test_login_with_registered_user_returns_tokens():
    client = Client()
    client.post(
        "/register/", data=json.dumps(CREDENCIALES), content_type="application/json"
    )

    resp = client.post(
        "/login/",
        data=json.dumps(
            {
                "username": CREDENCIALES["username"],
                "password": CREDENCIALES["password"],
            }
        ),
        content_type="application/json",
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "access" in body and "refresh" in body


@pytest.mark.django_db
def test_login_with_wrong_password_returns_401():
    client = Client()
    client.post(
        "/register/", data=json.dumps(CREDENCIALES), content_type="application/json"
    )

    resp = client.post(
        "/login/",
        data=json.dumps(
            {"username": CREDENCIALES["username"], "password": "incorrecta"}
        ),
        content_type="application/json",
    )
    assert resp.status_code == 401
