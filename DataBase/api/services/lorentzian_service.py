"""
Servicio del Filtro de Difusión Anisotrópica Lorentzian (f1) y motor Perona–Malik 2D.

Basado en el paquete científico TodoOperadoresDifusion (05_Supplemental_File/code):
- conductance.py  -> f1_lorentzian
- perona_malik.py -> perona_malik_2d (esquema explícito de 4 vecinos, versión NumPy)

Fórmula de conductancia (Perona–Malik 1):
    c_1(x, C) = 1 / (1 + (x / C)^2)

Ecuación de actualización discreta (vecinos N, S, E, W):
    I^{n+1} = I^n + λ * Σ_{p ∈ {N,S,E,W}} c(|∇_p I|, C) * ∇_p I

Donde:
- x = |∇_p I| es la diferencia de intensidad entre un píxel y su vecino p.
- C es el umbral de contraste que separa "ruido" (x << C) de "borde" (x >> C).
- λ es la velocidad de difusión (máximo 0.25 para estabilidad con 4 vecinos).
- n_iter es el número de iteraciones (5 por defecto, como en el artículo).

Calibración de C para BrainWeb:
    El artículo usa C = 890 en CT de 12 bits (0–4095), que reescalado a [0, 255]
    da C ≈ 55. Sin embargo, al medir el MSE contra el volumen limpio
    ({class}_{modality}_pn0_rf0) en cortes axiales de T1, T2 y PD, C = 55
    empeora la imagen con ruido de 1–5 %. El C óptimo crece con el ruido
    (≈2 con 1 %, 6–8 con 3 %, 10–12 con 5 %, 15 con 7 %, 20 con 9 %).
    Se usa C = 12 por defecto: reduce el error entre 11 % y 48 % con ruido
    de 3 a 9 %. Con ruido de 1 % conviene un C menor (≈2) vía el parámetro C.

El motor `perona_malik_2d` es genérico: recibe cualquier función de conductancia
c(x, C), así que los demás filtros (f2, f3, f4) pueden reutilizarlo.

Uso típico sobre un corte extraído en /slice:
    normalized = normalize_to_255(slc)
    filtered = apply_lorentzian_filter(normalized, C=12.0, n_iter=5, lam=0.25)
    png_ready = np.clip(filtered, 0, 255).astype(np.uint8)
"""

from __future__ import annotations

from typing import Any, Callable, Dict

import numpy as np

ConductanceFn = Callable[[np.ndarray, float], np.ndarray]

# Metadatos del filtro para el catálogo de la API y el frontend
# (mismo esquema que LECLERC_METADATA en leclerc_service.py).
LORENTZIAN_METADATA: Dict[str, Any] = {
    "id": "f1",
    "name": "Lorentzian (Perona–Malik 1)",
    "formula": "c(x, C) = 1 / (1 + (x / C)^2)",
    "formula_latex": r"c_1(x, C) = \frac{1}{1 + \left(\frac{x}{C}\right)^2}",
    "description": (
        "Filtro de difusión anisotrópica con decaimiento racional suave. "
        "Suaviza el ruido en regiones homogéneas y frena la difusión en los "
        "bordes anatómicos, favoreciendo los bordes de alto contraste sobre "
        "los de bajo contraste."
    ),
    "default_params": {
        "C": 12.0,  # calibrado en BrainWeb (ver docstring del módulo)
        "n_iter": 5,
        "lam": 0.25,
    },
    "param_limits": {
        "C": {"min": 1.0, "max": 200.0, "step": 1.0},
        "n_iter": {"min": 1, "max": 30, "step": 1},
        "lam": {"min": 0.01, "max": 0.25, "step": 0.01},
    },
}


def normalize_to_255(slice_2d: np.ndarray) -> np.ndarray:
    """
    Normaliza un corte 2D al rango [0, 255] usando los percentiles 2 y 98.

    Es la misma normalización que hace el endpoint /slice, pero devuelve
    float64 sin convertir a uint8, para poder filtrar antes de cuantizar.
    Si el corte es constante (p2 == p98) devuelve ceros sin dividir entre cero.
    """
    slc = np.asarray(slice_2d, dtype=np.float64)
    p2, p98 = np.percentile(slc, [2, 98])
    rng = p98 - p2 if p98 != p2 else 1.0
    return np.clip((slc - p2) / rng * 255.0, 0.0, 255.0)


def _safe_x_over_c(x: np.ndarray | float, C: float) -> np.ndarray:
    """Calcula x / C evitando la división por cero."""
    C_safe = float(max(C, np.finfo(np.float64).tiny))
    return np.asarray(x, dtype=np.float64) / C_safe


def f1_lorentzian(
    x: np.ndarray | float,
    C: float = 12.0,
    alpha: float = 1.0,
) -> np.ndarray:
    """
    Función de conductancia Lorentzian (Perona–Malik 1):
        c(x, C) = 1 / (1 + (x / C)^(1 + alpha))

    Con alpha = 1 (valor por defecto) es la fórmula clásica 1 / (1 + (x/C)^2).

    Parámetros:
    -----------
    x     : Magnitud del gradiente |∇I| >= 0. Escalar o array de NumPy.
    C     : Umbral de contraste (C > 0).
    alpha : Exponente de la versión generalizada (1.0 en el artículo).

    Retorna:
    --------
    Conductancia en el intervalo (0, 1].
    - Si x = 0 (zona plana), c = 1.0 (máxima difusión).
    - Si x = C, c = 0.5.
    - Si x >> C (borde), c -> 0.0 (se frena la difusión y se conserva el borde).
    """
    z = _safe_x_over_c(x, C)
    return 1.0 / (1.0 + np.power(z, 1.0 + alpha))


def perona_malik_2d(
    image: np.ndarray,
    conductance: ConductanceFn,
    C: float,
    n_iter: int = 5,
    lam: float = 0.25,
) -> np.ndarray:
    """
    Motor de difusión anisotrópica de Perona–Malik en 2D (esquema de 4 vecinos).

    Ecuación de actualización discreta:
        I^{n+1} = I^n + λ * Σ_{p ∈ {N,S,E,W}} c(|∇_p I|, C) * ∇_p I

    En los bordes de la imagen el flujo hacia afuera es cero, así que la
    intensidad media se conserva.

    Parámetros:
    -----------
    image       : Matriz 2D (alto, ancho). Se convierte a float64; no se modifica.
    conductance : Función de conductancia c(x, C) con valores en [0, 1]
                  (por ejemplo f1_lorentzian).
    C           : Umbral de contraste (float > 0).
    n_iter      : Cantidad de iteraciones (int >= 0). Por defecto 5.
    lam         : Constante de velocidad λ (0 < λ <= 0.25). Por defecto 0.25.

    Retorna:
    --------
    np.ndarray 2D (float64) con la imagen filtrada.
    """
    I = np.array(image, dtype=np.float64, copy=True)

    if I.ndim != 2:
        raise ValueError(f"Se esperaba una imagen 2D (alto, ancho); se recibió la forma {I.shape}")

    n_iter = int(n_iter)
    if n_iter < 0:
        raise ValueError("n_iter debe ser mayor o igual a 0")

    lam = float(lam)
    if not 0.0 < lam <= 0.25 + 1e-12:
        raise ValueError("λ debe estar en el rango (0, 0.25] para que el esquema sea estable")

    C = float(C)
    if not (np.isfinite(C) and C > 0.0):
        raise ValueError("C debe ser un número positivo")

    for _ in range(n_iter):
        dN = np.zeros_like(I)
        dS = np.zeros_like(I)
        dE = np.zeros_like(I)
        dW = np.zeros_like(I)

        # Diferencias vecino - píxel en cada dirección (cero en el borde)
        dN[1:, :] = I[:-1, :] - I[1:, :]    # Norte
        dS[:-1, :] = I[1:, :] - I[:-1, :]   # Sur
        dE[:, :-1] = I[:, 1:] - I[:, :-1]   # Este
        dW[:, 1:] = I[:, :-1] - I[:, 1:]    # Oeste

        stacked = np.stack((dN, dS, dE, dW), axis=0)
        flux = (conductance(np.abs(stacked), C) * stacked).sum(axis=0)

        I = I + lam * flux

    return I


def apply_lorentzian_filter(
    slice_2d: np.ndarray,
    C: float | None = None,
    n_iter: int | None = None,
    lam: float | None = None,
) -> np.ndarray:
    """
    Aplica el filtro Lorentzian (f1) a un corte 2D, lista para usar en endpoints.

    Los parámetros que no se envíen toman su valor por defecto de
    LORENTZIAN_METADATA (C = 12.0, n_iter = 5, lam = 0.25).

    Parámetros:
    -----------
    slice_2d : Matriz 2D del corte, normalizada a [0, 255] (ver normalize_to_255).
    C        : Umbral de contraste (opcional).
    n_iter   : Número de iteraciones (opcional).
    lam      : Factor de difusión λ (opcional).

    Retorna:
    --------
    np.ndarray 2D (float64) filtrado, dentro del rango de valores de la entrada.
    """
    defaults = LORENTZIAN_METADATA["default_params"]
    c_val = float(C) if C is not None else defaults["C"]
    iter_val = int(n_iter) if n_iter is not None else defaults["n_iter"]
    lam_val = float(lam) if lam is not None else defaults["lam"]

    return perona_malik_2d(slice_2d, f1_lorentzian, C=c_val, n_iter=iter_val, lam=lam_val)
