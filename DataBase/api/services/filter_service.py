"""
Difusión anisotrópica de Perona–Malik aplicada a cortes 2D.

Solo está implementado f3 (Vera / Exponential Swish). Para añadir otro filtro,
agrega una entrada en FILTERS con su función de conductancia y sus parámetros.

Trabaja sobre imágenes ya normalizadas a 0–255 (como las que devuelve /slice).
"""
import numpy as np


def f3_conductance(x, C):
    """
    c(x, C) = 1 / (1 + exp(x / C)), escrita de forma estable como
    0.5 * (1 - tanh(x / (2C))). Ambas expresiones son iguales.

    x pequeño (zona homogénea)  -> c cercano a 0.5 y el suavizado actúa.
    x grande (borde)            -> c tiende a 0 y el suavizado se frena.
    """
    x = np.asarray(x, dtype=np.float64)
    return 0.5 * (1.0 - np.tanh(x / (2.0 * C)))


def perona_malik_2d(img, conductance, C, n_iter=5, lam=0.25):
    """
    Esquema explícito con 4 vecinos (N, S, E, W).
    lam debe ser <= 0.25 para que el esquema sea estable.
    """
    I = np.array(img, dtype=np.float64, copy=True)
    for _ in range(n_iter):
        # Diferencias vecino - píxel en cada dirección
        dN = np.zeros_like(I); dN[1:, :]  = I[:-1, :] - I[1:, :]
        dS = np.zeros_like(I); dS[:-1, :] = I[1:, :]  - I[:-1, :]
        dE = np.zeros_like(I); dE[:, :-1] = I[:, 1:]  - I[:, :-1]
        dW = np.zeros_like(I); dW[:, 1:]  = I[:, :-1] - I[:, 1:]
        I += lam * (
            conductance(np.abs(dN), C) * dN
            + conductance(np.abs(dS), C) * dS
            + conductance(np.abs(dE), C) * dE
            + conductance(np.abs(dW), C) * dW
        )
    return I


# Registro de filtros disponibles.
# C = 26 es un valor de partida sobre la escala 0–255. No viene de los archivos
# del proyecto: ajústalo con el parámetro ?C= del endpoint /slice.
FILTERS = {
    "f3": {
        "label": "f3 Vera",
        "conductance": f3_conductance,
        "C": 26.0,
        "n_iter": 5,
        "lam": 0.25,
    },
}


def apply_filter(img255, filter_id, C=None, n_iter=None, lam=None):
    """Aplica el filtro indicado a una imagen float en escala 0–255. Devuelve float en 0–255."""
    spec = FILTERS[filter_id]
    c = spec["C"] if C is None else float(C)
    it = spec["n_iter"] if n_iter is None else int(n_iter)
    lm = spec["lam"] if lam is None else float(lam)
    out = perona_malik_2d(img255, spec["conductance"], c, it, lm)
    return np.clip(out, 0, 255)
