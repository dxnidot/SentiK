import numpy as np

def euclidean_distance(point1, point2):
    """
    Calcula la distancia euclidiana entre dos puntos.

    :param point1: np.array, coordenadas del primer punto
    :param point2: np.array, coordenadas del segundo punto
    :return: float, distancia euclidiana
    """
    return np.sqrt(np.sum((point1 - point2) ** 2))


def kmeans_custom(data, k, max_iters=100, tolerance=1e-4):
    """
    Implementación manual de K-means.

    :param data: np.array, datos de entrada, forma (n_samples, n_features)
    :param k: int, número de clústeres
    :param max_iters: int, número máximo de iteraciones
    :param tolerance: float, tolerancia para la convergencia
    :return: dict, con claves:
             - 'centroids': np.array de forma (k, n_features)
             - 'labels': np.array de forma (n_samples,)
             - 'inertia': suma de distancias cuadradas dentro de los clústeres
    """
    n_samples, n_features = data.shape
    centroids = data[np.random.choice(n_samples, k, replace=False)]

    for _ in range(max_iters):
        # Asignar puntos a los clústeres más cercanos
        labels = np.array([
            np.argmin([euclidean_distance(point, centroid) for centroid in centroids])
            for point in data
        ])

        # Calcular nuevos centroides
        new_centroids = np.array([data[labels == j].mean(axis=0) for j in range(k)])

        # Verificar convergencia
        if np.linalg.norm(new_centroids - centroids) < tolerance:
            break

        centroids = new_centroids

    # Calcular la inercia
    inertia = sum([
        euclidean_distance(data[i], centroids[labels[i]]) ** 2
        for i in range(n_samples)
    ])

    return {
        "centroids": centroids,
        "labels": labels,
        "inertia": inertia
    }
