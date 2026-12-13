"""Motor de agrupamiento de sentimientos: vectoriza texto via el lexicon
y usa kmeans_custom para agrupar frases por similitud emocional."""
import numpy as np

from .kmeans import kmeans_custom
from ..data.lexicon import lexicon


class AnalisisClusteringError(ValueError):
    """Error de validacion del analisis, con mensaje tecnico y uno de usuario."""

    def __init__(self, error, message):
        super().__init__(error)
        self.message = message


def obtener_sentimiento(palabra):
    """Obtiene el vector de emociones para una palabra especifica."""
    if palabra in lexicon:
        return np.array(lexicon[palabra])
    return np.zeros(6)  # Vector neutro si la palabra no esta en el lexicon


def encontrar_k_optimo(data, max_k=7):
    """
    Encuentra el numero optimo de clusters utilizando la metrica de inercia.
    Se detiene en el valor que muestre el mayor "codo" en la grafica.
    """
    inercia = []
    for k in range(1, min(max_k, len(data)) + 1):
        resultado_kmeans = kmeans_custom(data, k)
        inercia.append(resultado_kmeans["inertia"])

    codo = 0
    if len(inercia) > 2:
        diferencias = np.diff(inercia)
        segundas_diferencias = np.diff(diferencias)
        codo = np.argmax(-segundas_diferencias) + 2  # +2 para compensar el offset

    return codo if codo > 0 else 1  # Si no se encuentra codo, retornar 1 cluster


def _vectorizar_textos(textos):
    X = []
    frases_map = []
    for texto in textos:
        palabras = texto.lower().split()
        vector_emocional = np.zeros(6)
        for palabra in palabras:
            vector_emocional += obtener_sentimiento(palabra)
        if np.any(vector_emocional):  # Agregar solo si hay sentimientos
            X.append(vector_emocional)
            frases_map.append(texto)
    return X, frases_map


def analizar_sentimientos(textos):
    """
    Agrupa una lista de textos por similitud emocional.

    :return: dict con 'clusters' (centroides por emocion), 'palabras'
             (texto + cluster asignado) y 'k' (numero de clusters usado).
    :raises AnalisisClusteringError: sin sentimientos detectados, o si el
             k optimo encontrado excede el numero de textos utilizables.
    """
    X, frases_map = _vectorizar_textos(textos)

    if not X:
        raise AnalisisClusteringError(
            'No se encontraron sentimientos en los textos proporcionados.',
            'Intente con textos diferentes o revise el lexicon.',
        )

    X = np.array(X)

    k = encontrar_k_optimo(X)
    if k > X.shape[0]:
        raise AnalisisClusteringError(
            f'El número de clusters (k={k}) no puede ser mayor al número de textos ({X.shape[0]}).',
            'Intente con más textos o revise la lógica de selección de k.',
        )

    resultado_kmeans = kmeans_custom(X, k)
    labels = resultado_kmeans["labels"]
    centroids = resultado_kmeans["centroids"]

    clusters = [
        {
            "Alegría": float(centroide[0]) if not np.isnan(centroide[0]) else 0,
            "Tristeza": float(centroide[1]) if not np.isnan(centroide[1]) else 0,
            "Ira": float(centroide[2]) if not np.isnan(centroide[2]) else 0,
            "Sorpresa": float(centroide[3]) if not np.isnan(centroide[3]) else 0,
            "Miedo": float(centroide[4]) if not np.isnan(centroide[4]) else 0,
            "Disgusto": float(centroide[5]) if not np.isnan(centroide[5]) else 0,
        } for centroide in centroids
    ]

    palabras = [
        {
            "texto": frase,
            "cluster": f"Cluster {label + 1}"
        } for frase, label in zip(frases_map, labels)
    ]

    return {"clusters": clusters, "palabras": palabras, "k": k}
