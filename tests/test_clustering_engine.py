import numpy as np
import pytest

from analysis.engines.clustering import analizar_sentimientos, AnalisisClusteringError

TEXTOS = [
    "estoy muy feliz hoy",
    "que tristeza tan grande",
    "esto me da mucho miedo",
]


def test_analizar_sentimientos_returns_clusters_and_palabras():
    np.random.seed(42)
    resultado = analizar_sentimientos(TEXTOS)
    assert resultado["k"] > 0
    assert len(resultado["clusters"]) == resultado["k"]
    assert len(resultado["palabras"]) == len(TEXTOS)


def test_analizar_sentimientos_sin_sentimientos_detectados():
    with pytest.raises(AnalisisClusteringError) as exc_info:
        analizar_sentimientos(["xyz abc qwerty"])
    assert "no se encontraron sentimientos" in str(exc_info.value).lower()
