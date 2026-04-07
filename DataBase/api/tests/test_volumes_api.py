"""
Tests de integración para los endpoints de volúmenes MRI.

Ejecutar:
    cd DataBase/api && python -m pytest tests/ -v
"""
import sys
from pathlib import Path

# Agregar el directorio api/ al path para imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from app import app


@pytest.fixture
def client():
    """Cliente de prueba Flask."""
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


# ── Listado ──────────────────────────────────────────────────────────────────

def test_list_volumes(client):
    """GET /api/volumes retorna 200 con estructura correcta."""
    r = client.get("/api/volumes")
    assert r.status_code == 200
    data = r.get_json()
    assert "items" in data
    assert "pagination" in data
    assert "filters" in data
    assert data["pagination"]["total"] == 108


def test_list_volumes_pagination(client):
    """Paginación retorna la cantidad correcta de items."""
    r = client.get("/api/volumes?page=2&page_size=5")
    assert r.status_code == 200
    data = r.get_json()
    assert len(data["items"]) == 5
    assert data["pagination"]["page"] == 2
    assert data["pagination"]["page_size"] == 5


# ── Filtros ──────────────────────────────────────────────────────────────────

def test_filter_by_class(client):
    """Filtrar por class=ms retorna solo volúmenes MS."""
    r = client.get("/api/volumes?class=ms&page_size=100")
    data = r.get_json()
    assert data["pagination"]["total"] == 54
    assert all(v["class"] == "ms" for v in data["items"])


def test_filter_by_modality(client):
    """Filtrar por modality=T1 retorna 36 volúmenes (18 normal + 18 ms)."""
    r = client.get("/api/volumes?modality=T1&page_size=100")
    data = r.get_json()
    assert data["pagination"]["total"] == 36
    assert all(v["modality"] == "T1" for v in data["items"])


def test_filter_combined(client):
    """Filtros combinados: normal + PD + noise=0 retorna 3 (rf 0, 20, 40)."""
    r = client.get("/api/volumes?class=normal&modality=PD&noise=0&page_size=100")
    data = r.get_json()
    assert data["pagination"]["total"] == 3
    rfs = sorted(v["rf"] for v in data["items"])
    assert rfs == ["0", "20", "40"]


# ── Detalle ──────────────────────────────────────────────────────────────────

def test_get_volume_detail(client):
    """GET /api/volumes/<id> retorna detalle con exists=True."""
    r = client.get("/api/volumes/normal_t1_pn0_rf0")
    assert r.status_code == 200
    data = r.get_json()
    assert data["volume_id"] == "normal_t1_pn0_rf0"
    assert data["exists"] is True
    assert data["class"] == "normal"
    assert data["modality"] == "T1"


def test_get_volume_not_found(client):
    """GET /api/volumes/<id_inexistente> retorna 404."""
    r = client.get("/api/volumes/inexistente_xyz")
    assert r.status_code == 404


# ── Descarga ─────────────────────────────────────────────────────────────────

def test_download_volume(client):
    """GET /api/volumes/<id>/download retorna archivo gzip > 1MB."""
    r = client.get("/api/volumes/normal_t1_pn0_rf0/download")
    assert r.status_code == 200
    assert "gzip" in r.content_type
    assert r.content_length > 1_000_000


def test_download_volume_not_found(client):
    """GET /api/volumes/<id_inexistente>/download retorna 404."""
    r = client.get("/api/volumes/inexistente_xyz/download")
    assert r.status_code == 404


# ── Integridad ───────────────────────────────────────────────────────────────

def test_all_volumes_exist_on_disk(client):
    """Todos los 108 volúmenes del índice deben existir en disco."""
    r = client.get("/api/volumes?page_size=200")
    data = r.get_json()
    assert data["pagination"]["total"] == 108
    missing = [v["volume_id"] for v in data["items"] if not v["exists"]]
    assert missing == [], f"Volúmenes sin archivo en disco: {missing}"


def test_paths_are_portable(client):
    """Ningún path en la respuesta debe contener rutas absolutas o backslashes."""
    r = client.get("/api/volumes?page_size=200")
    data = r.get_json()
    for v in data["items"]:
        path = v["path"]
        assert "\\" not in path, f"Backslash en path: {path}"
        assert not path.startswith("/"), f"Ruta absoluta Linux: {path}"
        assert ":" not in path, f"Ruta absoluta Windows: {path}"
