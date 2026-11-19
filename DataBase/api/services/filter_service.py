"""
Servicio unificado de Filtros de Difusión Anisotrópica (filter_service).

Provee el punto de entrada para aplicar filtros de difusión sobre cortes 2D
y el catálogo de operadores disponibles para la API y el Frontend.
"""

from __future__ import annotations
from typing import Any, Callable, Dict
import numpy as np

from services.leclerc_service import (
    LECLERC_METADATA,
    apply_leclerc_filter,
    f2_leclerc,
    perona_malik_2d_leclerc,
)

# Registro de funciones de conductancia disponibles
CONDUCTANCE_OPERATORS: Dict[str, Callable[[np.ndarray, float], np.ndarray]] = {
    "f2": f2_leclerc,
}

# Catálogo completo de metadatos de los filtros
FILTERS_CATALOG: Dict[str, Dict[str, Any]] = {
    "f2": LECLERC_METADATA,
}


def get_available_filters() -> list[Dict[str, Any]]:
    """Devuelve la lista de filtros disponibles con sus metadatos y parámetros."""
    return list(FILTERS_CATALOG.values())


def apply_diffusion_filter(
    slice_2d: np.ndarray,
    operator: str = "f2",
    C: float | None = None,
    n_iter: int | None = None,
    lam: float | None = None,
) -> np.ndarray:
    """
    Aplica un filtro de difusión anisotrópica sobre un corte 2D.

    Parámetros:
    -----------
    slice_2d : np.ndarray (H, W) con valores de intensidad (ej. rango 0-255).
    operator : Identificador del filtro ('f2' Leclerc, 'f1', 'f3', 'f4', etc.).
    C        : Umbral de gradiente (opcional; usa el default del filtro si es None).
    n_iter   : Número de iteraciones (opcional; default 5).
    lam      : Factor de difusión lambda (opcional; default 0.25).

    Retorna:
    --------
    np.ndarray (H, W) float64 con el corte filtrado.
    """
    op = operator.lower() if operator else "none"

    if op in ("none", "original", ""):
        return slice_2d

    if op == "f2" or op == "leclerc":
        return apply_leclerc_filter(slice_2d, C=C, n_iter=n_iter, lam=lam)

    # Si se solicitan otros operadores que aún no se han registrado:
    if op in CONDUCTANCE_OPERATORS:
        meta = FILTERS_CATALOG.get(op, {}).get("default_params", {"C": 36.0, "n_iter": 5, "lam": 0.25})
        c_val = float(C) if C is not None else meta["C"]
        iter_val = int(n_iter) if n_iter is not None else meta["n_iter"]
        lam_val = float(lam) if lam is not None else meta["lam"]
        return perona_malik_2d_leclerc(slice_2d, C=c_val, n_iter=iter_val, lam=lam_val)

    raise ValueError(f"Filtro '{operator}' no soportado. Disponibles: {list(FILTERS_CATALOG.keys()) + ['none']}")
