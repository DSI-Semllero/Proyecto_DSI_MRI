"""Filtro Bravo (difusión anisotrópica Perona–Malik) para cortes 2D.

Conductancia f4 "Bravo" (Diffusion (1).pdf, ec. 2; conductance.py del paquete
TodoOperadoresDifusion):

    c(x) = 1 / (1 + exp(x / C) / C),   x = |∇I| >= 0,   C > 0

Esquema explícito de 4 vecinos (igual a perona_malik.py):

    I^{n+1} = I^n + lambda * sum_{N,S,E,W} c(|∇_p I|) * ∇_p I,   lambda <= 0.25
"""
from __future__ import annotations

import io
from functools import lru_cache

import numpy as np
from PIL import Image

# Rangos de seguridad (evitan peticiones muy costosas o inestables)
MAX_ITER = 50
MAX_LAMBDA = 0.25  # estabilidad del esquema explícito de 4 vecinos


def bravo_conductance(x: np.ndarray, C: float) -> np.ndarray:
    """f4 Bravo: 1 / (1 + exp(x/C)/C)."""
    C = float(max(C, 1e-12))
    z = np.clip(np.asarray(x, dtype=np.float64) / C, -60.0, 60.0)
    return 1.0 / (1.0 + np.exp(z) / C)


def perona_malik_bravo(img: np.ndarray, C: float, n_iter: int, lam: float) -> np.ndarray:
    """Aplica n_iter pasos de Perona–Malik con conductancia Bravo a una imagen 2D."""
    if lam > MAX_LAMBDA + 1e-12:
        raise ValueError("lambda > 0.25 es inestable para el esquema de 4 vecinos")
    I = np.asarray(img, dtype=np.float64)
    for _ in range(int(n_iter)):
        dN = np.zeros_like(I); dS = np.zeros_like(I)
        dE = np.zeros_like(I); dW = np.zeros_like(I)
        dN[1:, :] = I[:-1, :] - I[1:, :]
        dS[:-1, :] = I[1:, :] - I[:-1, :]
        dE[:, :-1] = I[:, 1:] - I[:, :-1]
        dW[:, 1:] = I[:, :-1] - I[:, 1:]
        flux = sum(bravo_conductance(np.abs(d), C) * d for d in (dN, dS, dE, dW))
        I = I + lam * flux
    return I


@lru_cache(maxsize=256)
def _filter_png_cached(png_bytes: bytes, C: float, n_iter: int, lam: float) -> bytes:
    im = Image.open(io.BytesIO(png_bytes))
    alpha = im.getchannel("A") if im.mode in ("RGBA", "LA") else None
    gray = np.asarray(im.convert("L"), dtype=np.float64)

    out = perona_malik_bravo(gray, C, n_iter, lam)
    out = np.clip(np.rint(out), 0, 255).astype(np.uint8)

    res = Image.fromarray(out, mode="L")
    if alpha is not None:
        res = res.convert("RGBA")
        res.putalpha(alpha)
    buf = io.BytesIO()
    res.save(buf, format="PNG")
    return buf.getvalue()


def apply_bravo_to_png(png_bytes: bytes, C: float = 20.0, n_iter: int = 5, lam: float = 0.25) -> bytes:
    """PNG de entrada -> PNG filtrado con Bravo (valida y acota parámetros)."""
    C = float(C)
    n_iter = int(n_iter)
    lam = float(lam)
    if not (0 < C <= 1e5):
        raise ValueError("C debe estar en (0, 100000]")
    if not (0 <= n_iter <= MAX_ITER):
        raise ValueError(f"iter debe estar entre 0 y {MAX_ITER}")
    if not (0 < lam <= MAX_LAMBDA):
        raise ValueError("lambda debe estar en (0, 0.25]")
    return _filter_png_cached(png_bytes, C, n_iter, lam)
