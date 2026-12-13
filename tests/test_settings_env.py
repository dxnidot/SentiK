"""
Verifica que DEBUG, ALLOWED_HOSTS y CORS salgan de variables de entorno,
con valores seguros por defecto. Corre config/settings.py en un proceso
aparte (no config/settings_test.py) porque Django no permite reconfigurar
settings ya cargadas en el mismo proceso.
"""
import json
import os
import subprocess
import sys

SNIPPET = (
    "import config.settings as s, json; "
    "print(json.dumps({"
    "'DEBUG': s.DEBUG, "
    "'ALLOWED_HOSTS': s.ALLOWED_HOSTS, "
    "'CORS_ALLOW_ALL_ORIGINS': s.CORS_ALLOW_ALL_ORIGINS, "
    "'CORS_ALLOWED_ORIGINS': s.CORS_ALLOWED_ORIGINS}))"
)


def _load_settings(env_overrides):
    env = os.environ.copy()
    for key in ('DJANGO_DEBUG', 'DJANGO_ALLOWED_HOSTS', 'DJANGO_CORS_ALLOWED_ORIGINS'):
        env.pop(key, None)
    env.update(env_overrides)
    env.setdefault('DJANGO_SECRET_KEY', 'test-secret')
    env.setdefault('DB_NAME', 'test')
    env.setdefault('DB_USER', 'test')
    env.setdefault('DB_PASSWORD', 'test')
    env.setdefault('DB_HOST', 'localhost')
    env.setdefault('DB_PORT', '3306')

    result = subprocess.run(
        [sys.executable, '-c', SNIPPET],
        cwd=os.path.dirname(os.path.dirname(__file__)),
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_sin_variables_definidas_arranca_seguro():
    settings = _load_settings({})
    assert settings['DEBUG'] is False
    assert settings['ALLOWED_HOSTS'] == ['localhost', '127.0.0.1']
    assert '*' not in settings['ALLOWED_HOSTS']
    assert settings['CORS_ALLOW_ALL_ORIGINS'] is False
    assert settings['CORS_ALLOWED_ORIGINS'] == [
        'http://localhost:3000', 'http://127.0.0.1:3000'
    ]


def test_debug_1_activa_debug_localmente():
    settings = _load_settings({'DJANGO_DEBUG': '1'})
    assert settings['DEBUG'] is True


def test_allowed_hosts_y_cors_se_pueden_sobreescribir():
    settings = _load_settings({
        'DJANGO_ALLOWED_HOSTS': 'api.ejemplo.com,otro.ejemplo.com',
        'DJANGO_CORS_ALLOWED_ORIGINS': 'https://front.ejemplo.com',
    })
    assert settings['ALLOWED_HOSTS'] == ['api.ejemplo.com', 'otro.ejemplo.com']
    assert settings['CORS_ALLOWED_ORIGINS'] == ['https://front.ejemplo.com']
