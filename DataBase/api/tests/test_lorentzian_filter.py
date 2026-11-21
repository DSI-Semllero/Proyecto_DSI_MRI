"""
Tests del filtro de difusión anisotrópica Lorentzian (f1) y del motor Perona–Malik 2D.

Verifica:
1. Propiedades matemáticas de la conductancia f1_lorentzian.
2. Motor perona_malik_2d: identidad con 0 iteraciones, conservación de la media,
   principio del máximo, suavizado del ruido y preservación de bordes fuertes.
3. Validación de parámetros (λ, n_iter, C y dimensiones de la imagen).
4. Normalización del corte a [0, 255].
5. Función de alto nivel apply_lorentzian_filter y metadatos del catálogo.
6. Datos reales de BrainWeb: el filtro acerca un corte con ruido al corte limpio.

Ejecutar:
    cd DataBase/api && python -m pytest tests/test_lorentzian_filter.py -v
"""
import sys
from pathlib import Path

import nibabel as nib
import numpy as np
import pytest

# Agregar el directorio api/ al path para imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from services.file_service import resolve_volume_path
from services.lorentzian_service import (
    LORENTZIAN_METADATA,
    apply_lorentzian_filter,
    f1_lorentzian,
    normalize_to_255,
    perona_malik_2d,
)

C_DEFAULT = LORENTZIAN_METADATA["default_params"]["C"]


@pytest.fixture
def rng():
    """Generador aleatorio con semilla fija para que los tests sean reproducibles."""
    return np.random.default_rng(42)


# ── 1. Conductancia f1 Lorentzian ───────────────────────────────────────────

def test_f1_zero_gradient_is_one():
    """Con gradiente cero (zona plana) la conductancia es 1: máxima difusión."""
    assert np.isclose(f1_lorentzian(0.0, C=C_DEFAULT), 1.0)


def test_f1_at_threshold_is_half():
    """Cuando el gradiente es igual a C, la conductancia vale exactamente 0.5."""
    assert np.isclose(f1_lorentzian(C_DEFAULT, C=C_DEFAULT), 0.5)


def test_f1_strong_edge_stops_diffusion():
    """Con gradientes mucho mayores que C (bordes) la conductancia tiende a 0."""
    assert f1_lorentzian(10 * C_DEFAULT, C=C_DEFAULT) < 0.01


def test_f1_formula():
    """Coincide con 1 / (1 + (x/C)^2) para varios valores."""
    x = np.array([0.0, 3.0, 12.0, 40.0, 255.0])
    expected = 1.0 / (1.0 + (x / C_DEFAULT) ** 2)
    np.testing.assert_allclose(f1_lorentzian(x, C=C_DEFAULT), expected)


def test_f1_monotonic_and_bounded():
    """La conductancia decrece estrictamente con el gradiente y queda en (0, 1]."""
    x = np.linspace(0.0, 255.0, 200)
    c = f1_lorentzian(x, C=C_DEFAULT)
    assert np.all(np.diff(c) < 0)
    assert np.all((c > 0.0) & (c <= 1.0))


# ── 2. Motor Perona–Malik 2D ────────────────────────────────────────────────

def test_zero_iterations_returns_same_image(rng):
    """Con 0 iteraciones devuelve una copia idéntica de la imagen."""
    img = rng.uniform(0, 255, (20, 30))
    out = perona_malik_2d(img, f1_lorentzian, C=C_DEFAULT, n_iter=0)
    np.testing.assert_array_equal(out, img)
    assert out is not img


def test_constant_image_is_unchanged():
    """Una imagen constante no tiene gradientes, así que no cambia."""
    img = np.full((32, 32), 120.0)
    out = perona_malik_2d(img, f1_lorentzian, C=C_DEFAULT, n_iter=10)
    np.testing.assert_allclose(out, img)


def test_preserves_shape_and_returns_float64(rng):
    """Mantiene la forma 2D y devuelve float64 aunque la entrada sea uint8."""
    img = rng.integers(0, 256, (40, 25)).astype(np.uint8)
    out = perona_malik_2d(img, f1_lorentzian, C=C_DEFAULT, n_iter=3)
    assert out.shape == (40, 25)
    assert out.dtype == np.float64


def test_does_not_modify_input(rng):
    """El motor no altera el arreglo de entrada."""
    img = rng.uniform(0, 255, (30, 30))
    original = img.copy()
    perona_malik_2d(img, f1_lorentzian, C=C_DEFAULT, n_iter=5)
    np.testing.assert_array_equal(img, original)


def test_conserves_mean_intensity(rng):
    """Con flujo nulo en los bordes, la intensidad media se conserva."""
    img = rng.uniform(0, 255, (50, 50))
    out = perona_malik_2d(img, f1_lorentzian, C=C_DEFAULT, n_iter=10)
    assert np.isclose(out.mean(), img.mean(), rtol=0, atol=1e-9)


def test_maximum_principle(rng):
    """Con λ <= 0.25 la salida no sale del rango [mín, máx] de la entrada."""
    img = rng.uniform(0, 255, (50, 50))
    out = perona_malik_2d(img, f1_lorentzian, C=C_DEFAULT, n_iter=10)
    assert out.min() >= img.min() - 1e-9
    assert out.max() <= img.max() + 1e-9


def test_reduces_noise_in_flat_region(rng):
    """En una región homogénea con ruido gaussiano, el ruido se atenúa."""
    noisy = 100.0 + rng.normal(0.0, 5.0, size=(64, 64))
    out = perona_malik_2d(noisy, f1_lorentzian, C=C_DEFAULT, n_iter=5)
    assert out.std() < 0.6 * noisy.std()


def test_preserves_strong_edge():
    """Un borde de alto contraste (salto de 200) se conserva casi intacto."""
    img = np.zeros((32, 32))
    img[:, 16:] = 200.0
    out = perona_malik_2d(img, f1_lorentzian, C=C_DEFAULT, n_iter=5)
    jump = out[:, 16].mean() - out[:, 15].mean()
    assert jump > 190.0


def test_edge_preserved_better_than_isotropic_diffusion():
    """La difusión anisotrópica conserva el borde mucho mejor que la isotrópica (c = 1)."""
    img = np.zeros((32, 32))
    img[:, 16:] = 200.0

    def isotropic(x, C):
        return np.ones_like(x)

    out_f1 = perona_malik_2d(img, f1_lorentzian, C=C_DEFAULT, n_iter=5)
    out_iso = perona_malik_2d(img, isotropic, C=C_DEFAULT, n_iter=5)
    jump_f1 = out_f1[:, 16].mean() - out_f1[:, 15].mean()
    jump_iso = out_iso[:, 16].mean() - out_iso[:, 15].mean()
    assert jump_f1 > 2 * jump_iso


# ── 3. Validación de parámetros ─────────────────────────────────────────────

@pytest.mark.parametrize(
    "invalid",
    [
        {"lam": 0.30},          # λ > 0.25 es inestable
        {"lam": 0.0},           # λ debe ser positivo
        {"lam": -0.1},
        {"n_iter": -1},         # iteraciones negativas
        {"C": 0.0},             # C debe ser positivo
        {"C": -5.0},
        {"C": float("nan")},
    ],
)
def test_invalid_parameters_raise_value_error(invalid):
    """Parámetros fuera de rango lanzan ValueError."""
    params = {"C": C_DEFAULT, "n_iter": 5, "lam": 0.25}
    params.update(invalid)
    with pytest.raises(ValueError):
        perona_malik_2d(np.zeros((10, 10)), f1_lorentzian, **params)


@pytest.mark.parametrize("shape", [(10,), (4, 10, 10)])
def test_non_2d_input_raises_value_error(shape):
    """Solo se aceptan imágenes 2D (alto, ancho)."""
    with pytest.raises(ValueError):
        perona_malik_2d(np.zeros(shape), f1_lorentzian, C=C_DEFAULT)


# ── 4. Normalización a [0, 255] ─────────────────────────────────────────────

def test_normalize_to_255_range_and_dtype(rng):
    """El corte normalizado es float64 y ocupa todo el rango [0, 255]."""
    slc = rng.normal(1000.0, 300.0, (60, 60)).astype(np.float32)
    out = normalize_to_255(slc)
    assert out.dtype == np.float64
    assert out.min() == 0.0
    assert out.max() == 255.0


def test_normalize_matches_slice_endpoint_formula(rng):
    """Usa la misma fórmula (percentiles 2–98) que el endpoint /slice."""
    slc = rng.uniform(0, 3000, (30, 30)).astype(np.float32)
    p2, p98 = np.percentile(slc, [2, 98])
    expected = np.clip((slc - p2) / (p98 - p2) * 255, 0, 255)
    np.testing.assert_allclose(normalize_to_255(slc), expected, atol=1e-2)


def test_normalize_constant_slice_gives_zeros():
    """Un corte constante no provoca división por cero: devuelve ceros."""
    out = normalize_to_255(np.full((10, 10), 42.0))
    assert np.all(out == 0.0)


# ── 5. Función de alto nivel y metadatos ────────────────────────────────────

def test_apply_uses_default_parameters(rng):
    """Sin parámetros usa C, n_iter y λ por defecto del catálogo."""
    img = rng.uniform(0, 255, (40, 40))
    defaults = LORENTZIAN_METADATA["default_params"]
    expected = perona_malik_2d(
        img, f1_lorentzian, C=defaults["C"], n_iter=defaults["n_iter"], lam=defaults["lam"]
    )
    np.testing.assert_allclose(apply_lorentzian_filter(img), expected)


def test_apply_respects_custom_parameters(rng):
    """Los parámetros enviados reemplazan a los valores por defecto."""
    img = rng.uniform(0, 255, (40, 40))
    expected = perona_malik_2d(img, f1_lorentzian, C=30.0, n_iter=3, lam=0.1)
    np.testing.assert_allclose(apply_lorentzian_filter(img, C=30.0, n_iter=3, lam=0.1), expected)


def test_metadata_schema():
    """Los metadatos siguen el esquema del catálogo de filtros (como f2 Leclerc)."""
    for key in ("id", "name", "formula", "formula_latex", "description",
                "default_params", "param_limits"):
        assert key in LORENTZIAN_METADATA
    assert LORENTZIAN_METADATA["id"] == "f1"
    assert LORENTZIAN_METADATA["default_params"] == {"C": 12.0, "n_iter": 5, "lam": 0.25}

    limits = LORENTZIAN_METADATA["param_limits"]
    for name, value in LORENTZIAN_METADATA["default_params"].items():
        assert limits[name]["min"] <= value <= limits[name]["max"]


# ── 6. Datos reales de BrainWeb ─────────────────────────────────────────────

_volume_cache: dict[str, np.ndarray] = {}


def _axial_slice(volume_id: str, index: int = 90) -> np.ndarray:
    """Extrae un corte axial igual que /slice (BrainWeb MNC: dim0 = axial)."""
    if volume_id not in _volume_cache:
        path, error = resolve_volume_path(volume_id)
        if error:
            pytest.skip(f"Volumen no disponible en disco: {error}")
        _volume_cache[volume_id] = nib.load(str(path)).get_fdata().astype(np.float32)
    data = _volume_cache[volume_id]
    return data[min(index, data.shape[0] - 1), :, :]


@pytest.mark.parametrize("modality", ["t1", "t2", "pd"])
def test_f1_reduces_error_on_brainweb_noisy_slice(modality):
    """
    Con ruido del 5 %, el corte filtrado se parece más al corte limpio (pn0)
    que el corte con ruido: el MSE baja al menos un 10 %.
    """
    reference = normalize_to_255(_axial_slice(f"normal_{modality}_pn0_rf0"))
    noisy = normalize_to_255(_axial_slice(f"normal_{modality}_pn5_rf0"))
    filtered = apply_lorentzian_filter(noisy)

    mse_noisy = np.mean((noisy - reference) ** 2)
    mse_filtered = np.mean((filtered - reference) ** 2)
    assert mse_filtered < 0.9 * mse_noisy
