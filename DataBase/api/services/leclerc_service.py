"""
Servicio del Filtro de Difusión Anisotrópica de Leclerc (f2).

Basado en el paquete científico TodoOperadoresDifusion:
- conductance.py (f2_leclerc)
- perona_malik.py (perona_malik_2d)

Fórmula matemática:
    c_2(x, C) = exp(-(x / C)^2)

Donde:
- x = |∇I| es la magnitud del gradiente local entre un píxel y sus vecinos.
- C es el umbral de contraste/gradiente. Calibrado a C ≈ 36.0 para imágenes BrainWeb en rango [0, 255].
- λ es la velocidad de difusión (máximo 0.25 para estabilidad con 4 vecinos).
- n_iter es el número de iteraciones (5 por defecto).
"""

from __future__ import annotations
from typing import Any, Dict
import numpy as np

# Metadatos del filtro para el catálogo de la API y el frontend
LECLERC_METADATA: Dict[str, Any] = {
    "id": "f2",
    "name": "Leclerc / Gaussiano (Perona–Malik 2)",
    "formula": "c(x, C) = exp(-(x / C)^2)",
    "formula_latex": r"c_2(x, C) = \exp\left(-\left(\frac{x}{C}\right)^2\right)",
    "description": (
        "Filtro de difusión anisotrópica con decaimiento exponencial cuadrático rápido. "
        "Preserva con rigidez los bordes anatómicos en neuroimágenes mientras atenúa "
        "el ruido en regiones homogéneas."
    ),
    "default_params": {
        "C": 36.0,
        "n_iter": 5,
        "lam": 0.25,
    },
    "param_limits": {
        "C": {"min": 1.0, "max": 200.0, "step": 1.0},
        "n_iter": {"min": 1, "max": 30, "step": 1},
        "lam": {"min": 0.01, "max": 0.25, "step": 0.01},
    },
}


def _safe_x_over_c(x: np.ndarray, C: float) -> np.ndarray:
    """Calcula x / C de forma segura evitando división por cero."""
    C_safe = float(max(C, np.finfo(np.float64).tiny))
    return np.asarray(x, dtype=np.float64) / C_safe


def f2_leclerc(x: np.ndarray | float, C: float = 36.0) -> np.ndarray | float:
    """
    Función de conductancia de Leclerc:
        c(x, C) = exp(-(x / C)^2)

    Parámetros:
    -----------
    x : Magnitud del gradiente |∇I| >= 0. Puede ser escalar o array de NumPy.
    C : Umbral de contraste (C > 0).

    Retorna:
    --------
    Conductancia en el intervalo (0, 1].
    - Si x = 0 (zona plana), c = 1.0 (máxima difusión).
    - Si x >> C (borde), c -> 0.0 (se detiene la difusión para preservar el borde).
    """
    z = _safe_x_over_c(x, C)
    return np.exp(-(z * z))


def perona_malik_2d_leclerc(
    image: np.ndarray,
    C: float = 36.0,
    n_iter: int = 5,
    lam: float = 0.25,
) -> np.ndarray:
    """
    Ejecuta el algoritmo iterativo de difusión anisotrópica 2D (esquema de 4 vecinos: N, S, E, W)
    utilizando el operador de conductancia de Leclerc (f2).

    Ecuación de actualización discreta:
        I^{n+1} = I^n + λ * ∑_{p ∈ {N,S,E,W}} c_2(|∇_p I|, C) * ∇_p I

    Parámetros:
    -----------
    image  : np.ndarray de 2 dimensiones (alto, ancho) en float64.
    C      : Umbral de contraste (float > 0). Por defecto 36.0.
    n_iter : Cantidad de iteraciones a ejecutar (int >= 0). Por defecto 5.
    lam    : Constante de velocidad λ (0 < λ <= 0.25). Por defecto 0.25.

    Retorna:
    --------
    np.ndarray 2D con la imagen filtrada (float64).
    """
    I = np.asarray(image, dtype=np.float64)

    if I.ndim != 2:
        raise ValueError(f"Se esperaba una imagen 2D (H, W), se recibió forma {I.shape}")
    if n_iter < 0:
        raise ValueError("n_iter debe ser mayor o igual a 0")
    if lam <= 0 or lam > 0.25 + 1e-12:
        raise ValueError("λ debe estar en el rango (0, 0.25] para estabilidad numérica")

    C = float(max(C, 1e-6))
    n_iter = int(n_iter)
    lam = float(lam)

    # Bucle iterativo de difusión
    for _ in range(n_iter):
        dN = np.zeros_like(I)
        dS = np.zeros_like(I)
        dE = np.zeros_like(I)
        dW = np.zeros_like(I)

        # Gradientes direccionales hacia los 4 vecinos
        dN[1:, :] = I[:-1, :] - I[1:, :]   # Norte
        dS[:-1, :] = I[1:, :] - I[:-1, :]  # Sur
        dE[:, :-1] = I[:, 1:] - I[:, :-1]  # Este
        dW[:, 1:] = I[:, :-1] - I[:, 1:]   # Oeste

        stacked = np.stack((dN, dS, dE, dW), axis=0)
        conductance = f2_leclerc(np.abs(stacked), C)
        flux = (conductance * stacked).sum(axis=0)

        I = I + lam * flux

    return I


def apply_leclerc_filter(
    slice_2d: np.ndarray,
    C: float | None = None,
    n_iter: int | None = None,
    lam: float | None = None,
) -> np.ndarray:
    """
    Función de alto nivel lista para conectar en endpoints y servicios.
    Toma un corte 2D (matriz 2D), aplica valores por defecto si no se especifican,
    ejecuta el filtro de Leclerc y asegura que la salida mantenga el rango adecuado.

    Parámetros:
    -----------
    slice_2d : Matriz 2D del corte (uint8 o float).
    C        : Umbral de contraste (opcional, default 36.0).
    n_iter   : Número de iteraciones (opcional, default 5).
    lam      : Factor de difusión lambda (opcional, default 0.25).

    Retorna:
    --------
    np.ndarray 2D procesado (float64, en el mismo rango de entrada).
    """
    defaults = LECLERC_METADATA["default_params"]
    c_val = float(C) if C is not None else defaults["C"]
    iter_val = int(n_iter) if n_iter is not None else defaults["n_iter"]
    lam_val = float(lam) if lam is not None else defaults["lam"]

    return perona_malik_2d_leclerc(slice_2d, C=c_val, n_iter=iter_val, lam=lam_val)
