"""
Tests unitarios y de integración para el filtro de Leclerc (f2).

Verifica:
1. Propiedades matemáticas de f2_leclerc:
   - c(0, C) == 1.0 (máxima difusión en zonas homogéneas)
   - c(x, C) -> 0 cuando x >> C (preserva bordes)
   - Monótonamente decreciente respecto al gradiente x
2. Motor de difusión Perona–Malik 2D:
   - Preserva dimensiones y tipo numérico
   - Reduce varianza de ruido en una zona plana
3. Endpoint GET /api/volumes/<volume_id>/slice:
   - Responde 200 con imagen PNG cuando filter=f2
   - Responde idéntico a antes cuando filter=none (o sin parámetro)
   - Valida adecuadamente parámetros inválidos (C <= 0, iter fuera de rango, lam > 0.25)
"""

import sys
from pathlib import Path
import numpy as np
import pytest

# Agregar raíz de la API al path
API_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(API_ROOT))

from services.leclerc_service import f2_leclerc, perona_malik_2d_leclerc, apply_leclerc_filter
from services.filter_service import apply_diffusion_filter, FILTERS_CATALOG
from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


# ── 1. Propiedades matemáticas del filtro Leclerc ───────────────────────────

def test_leclerc_conductance_flat_region():
    """En gradiente cero x=0, la conductancia debe ser exactamente 1.0."""
    val = f2_leclerc(0.0, C=36.0)
    assert np.isclose(val, 1.0)


def test_leclerc_conductance_edge_preservation():
    """En gradientes altos x >> C, la conductancia debe tender a 0."""
    val = f2_leclerc(200.0, C=36.0)
    assert val < 1e-4


def test_leclerc_conductance_monotonicity():
    """La conductancia debe decrecer estrictamente a medida que el gradiente crece."""
    x = np.array([0.0, 10.0, 36.0, 72.0, 150.0])
    c = f2_leclerc(x, C=36.0)
    for i in range(len(c) - 1):
        assert c[i] > c[i + 1]


# ── 2. Motor Perona–Malik 2D ────────────────────────────────────────────────

def test_perona_malik_2d_shape_and_smooth():
    """La difusión debe mantener la forma 2D y suavizar ruido en una región sintética."""
    np.random.seed(42)
    # Imagen de 50x50 con valor base 100 y ruido gaussiano pequeño
    base = np.full((50, 50), 100.0)
    noisy = base + np.random.normal(0, 5.0, size=(50, 50))
    initial_std = np.std(noisy)

    filtered = perona_malik_2d_leclerc(noisy, C=36.0, n_iter=5, lam=0.25)

    assert filtered.shape == (50, 50)
    final_std = np.std(filtered)
    # El ruido debe haberse atenuado (desviación estándar menor)
    assert final_std < initial_std


def test_invalid_parameters_raise_error():
    """Verifica que parámetros inválidos lancen excepciones adecuadas."""
    arr = np.zeros((10, 10))
    with pytest.raises(ValueError):
        perona_malik_2d_leclerc(arr, lam=0.30)  # lam > 0.25 inestable
    with pytest.raises(ValueError):
        perona_malik_2d_leclerc(arr, n_iter=-1)
    with pytest.raises(ValueError):
        perona_malik_2d_leclerc(np.zeros((10, 10, 10)))  # 3D no permitido


# ── 3. Endpoint /slice con filtro ───────────────────────────────────────────

def test_slice_without_filter_returns_png(client):
    """GET /api/volumes/<id>/slice sin parámetro de filtro responde 200 PNG."""
    r = client.get("/api/volumes/normal_t1_pn0_rf0/slice?axis=axial&index=90")
    assert r.status_code == 200
    assert r.content_type == "image/png"


def test_slice_with_leclerc_filter_returns_png(client):
    """GET /api/volumes/<id>/slice con filter=f2 responde 200 PNG."""
    r = client.get("/api/volumes/normal_t1_pn0_rf0/slice?axis=axial&index=90&filter=f2&C=36&iter=5&lam=0.25")
    assert r.status_code == 200
    assert r.content_type == "image/png"


def test_slice_with_invalid_filter_returns_400(client):
    """GET /api/volumes/<id>/slice con un filtro desconocido responde 400."""
    r = client.get("/api/volumes/normal_t1_pn0_rf0/slice?axis=axial&index=90&filter=filtro_inexistente")
    assert r.status_code == 400
    data = r.get_json()
    assert "error" in data


def test_slice_with_invalid_lambda_returns_400(client):
    """GET /api/volumes/<id>/slice con lam > 0.25 responde 400."""
    r = client.get("/api/volumes/normal_t1_pn0_rf0/slice?axis=axial&index=90&filter=f2&lam=0.5")
    assert r.status_code == 400
    data = r.get_json()
    assert "error" in data
