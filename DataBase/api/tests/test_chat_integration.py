"""
Tests de integración reales para /api/chat.
Requieren HF_API_KEY configurada en el entorno (.env o variable de entorno).
Hacen llamadas reales a HuggingFace — pueden tardar 10-30s cada uno.

Correr con:
    /home/stivenson/venv-mri/bin/pytest tests/test_chat_integration.py -v -s

Para omitirlos en CI (sin API key):
    /home/stivenson/venv-mri/bin/pytest tests/ -v --ignore=tests/test_chat_integration.py
"""
import pytest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app import app
from services.chat_service import HF_API_KEY

pytestmark = pytest.mark.skipif(
    not HF_API_KEY,
    reason="HF_API_KEY no configurada — tests de integración omitidos",
)


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


# ---------------------------------------------------------------------------
# Modo wizard (sin volume_id)
# ---------------------------------------------------------------------------

def test_integration_wizard_primera_pregunta(client):
    """El wizard responde con la primera pregunta y opciones válidas."""
    resp = client.post("/api/chat", json={
        "messages": [],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert isinstance(data["message"], str) and len(data["message"]) > 0
    assert isinstance(data["options"], list) and len(data["options"]) > 0
    assert data["volume_id"] is None
    assert data["restart_wizard"] is False


def test_integration_wizard_completa_4_parametros(client):
    """Con los 4 parámetros ya dados en el historial, el wizard retorna un volume_id."""
    messages = [
        {"role": "user", "content": "ms"},
        {"role": "assistant", "content": "¿Qué modalidad?"},
        {"role": "user", "content": "T2"},
        {"role": "assistant", "content": "¿Nivel de ruido?"},
        {"role": "user", "content": "3"},
        {"role": "assistant", "content": "¿Nivel de inhomogeneidad RF?"},
        {"role": "user", "content": "20"},
    ]
    resp = client.post("/api/chat", json={
        "messages": messages,
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["volume_id"] == "ms_t2_pn3_rf20"
    assert data["restart_wizard"] is False


# ---------------------------------------------------------------------------
# Modo QA (con volume_id) — respuestas sobre el volumen cargado
# ---------------------------------------------------------------------------

def test_integration_qa_responde_pregunta_sobre_volumen(client):
    """En modo QA, el LLM responde una pregunta sobre el volumen cargado."""
    resp = client.post("/api/chat", json={
        "messages": [
            {"role": "user", "content": "¿Qué significa el ruido gaussiano en esta imagen?"},
        ],
        "resolved_params": {"class": "ms", "modality": "T2", "noise": "3", "rf": "20"},
        "volume_id": "ms_t2_pn3_rf20",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert isinstance(data["message"], str) and len(data["message"]) > 10
    assert data["volume_id"] == "ms_t2_pn3_rf20"
    assert data["restart_wizard"] is False
    assert "[RESTART_WIZARD]" not in data["message"]


def test_integration_qa_no_responde_temas_fuera_de_scope(client):
    """El QA rechaza preguntas fuera del tema de neuroimagen."""
    resp = client.post("/api/chat", json={
        "messages": [
            {"role": "user", "content": "¿Cuál es la capital de Francia?"},
        ],
        "resolved_params": {"class": "normal", "modality": "T1", "noise": "0", "rf": "0"},
        "volume_id": "normal_t1_pn0_rf0",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert "neuroimagen" in data["message"].lower() or "volumen" in data["message"].lower()
    assert data["restart_wizard"] is False


def test_integration_qa_detecta_intencion_ver_otro_volumen(client):
    """El LLM detecta intención clara de ver otro volumen y retorna restart_wizard=True."""
    resp = client.post("/api/chat", json={
        "messages": [
            {"role": "user", "content": "quiero ver otro volumen diferente"},
        ],
        "resolved_params": {"class": "ms", "modality": "T2", "noise": "3", "rf": "20"},
        "volume_id": "ms_t2_pn3_rf20",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["restart_wizard"] is True
    assert "[RESTART_WIZARD]" not in data["message"]


def test_integration_qa_frase_ambigua_no_dispara_restart(client):
    """Una frase ambigua sobre el volumen NO dispara restart_wizard."""
    resp = client.post("/api/chat", json={
        "messages": [
            {"role": "user", "content": "¿qué diferencia hay entre T1 y T2?"},
        ],
        "resolved_params": {"class": "normal", "modality": "T1", "noise": "0", "rf": "0"},
        "volume_id": "normal_t1_pn0_rf0",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["restart_wizard"] is False
    assert "[RESTART_WIZARD]" not in data["message"]
