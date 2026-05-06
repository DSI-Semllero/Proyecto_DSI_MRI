import pytest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app import app

@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c

def test_chat_missing_hf_key_returns_503(client, monkeypatch):
    monkeypatch.setattr("routes.chat.HF_API_KEY", "")
    resp = client.post(
        "/api/chat",
        json={
            "messages": [],
            "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
        },
    )
    assert resp.status_code == 503
    data = resp.get_json()
    assert "error" in data

def test_chat_invalid_body_returns_400(client, monkeypatch):
    monkeypatch.setattr("routes.chat.HF_API_KEY", "hf_fake_key")
    resp = client.post("/api/chat", json={})
    assert resp.status_code == 400

def test_chat_calls_llm_and_returns_structured_response(client, monkeypatch):
    monkeypatch.setattr("routes.chat.HF_API_KEY", "hf_fake_key")
    fake_response = {
        "message": "¿Qué tipo de cerebro quieres explorar?",
        "options": ["Normal", "Esclerosis Múltiple"],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
        "volume_id": None,
        "approximated": False,
        "approximation_note": None,
        "restart_wizard": False,
    }
    monkeypatch.setattr("routes.chat.call_llm", lambda msgs, params: fake_response)
    resp = client.post(
        "/api/chat",
        json={
            "messages": [],
            "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
        },
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["message"] == "¿Qué tipo de cerebro quieres explorar?"
    assert data["options"] == ["Normal", "Esclerosis Múltiple"]
    assert data["volume_id"] is None

def test_chat_incomplete_resolved_params_returns_400(client, monkeypatch):
    monkeypatch.setattr("routes.chat.HF_API_KEY", "hf_fake_key")
    resp = client.post("/api/chat", json={
        "messages": [],
        "resolved_params": {"class": "normal"},  # missing modality, noise, rf
    })
    assert resp.status_code == 400

def test_chat_wizard_mode_always_has_restart_wizard_false(client, monkeypatch):
    """El campo restart_wizard siempre está presente y es False en modo wizard."""
    monkeypatch.setattr("routes.chat.HF_API_KEY", "fake-key")
    monkeypatch.setattr("routes.chat.call_llm", lambda messages, resolved_params: {
        "message": "¿Qué tipo de cerebro quieres explorar?",
        "options": ["Normal", "Esclerosis Múltiple"],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
        "volume_id": None,
        "approximated": False,
        "approximation_note": None,
        "restart_wizard": False,
    })
    resp = client.post("/api/chat", json={
        "messages": [],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert "restart_wizard" in data
    assert data["restart_wizard"] is False


def test_chat_qa_mode_restart_wizard_true_when_marker_detected(client, monkeypatch):
    """En modo QA, restart_wizard=True cuando el servicio lo retorna."""
    monkeypatch.setattr("routes.chat.HF_API_KEY", "fake-key")
    monkeypatch.setattr("routes.chat.call_qa_llm", lambda messages, volume_id, resolved_params: {
        "message": "Claro, vamos a elegir otro volumen.",
        "options": [],
        "resolved_params": {"class": "ms", "modality": "T2", "noise": "3", "rf": "20"},
        "volume_id": "ms_t2_pn3_rf20",
        "approximated": False,
        "approximation_note": None,
        "restart_wizard": True,
    })
    resp = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "quiero ver otro volumen"}],
        "resolved_params": {"class": "ms", "modality": "T2", "noise": "3", "rf": "20"},
        "volume_id": "ms_t2_pn3_rf20",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert "restart_wizard" in data
    assert data["restart_wizard"] is True


def test_chat_llm_runtime_error_returns_503(client, monkeypatch):
    monkeypatch.setattr("routes.chat.HF_API_KEY", "hf_fake_key")
    def raise_error(msgs, params):
        raise RuntimeError("HuggingFace timeout")
    monkeypatch.setattr("routes.chat.call_llm", raise_error)
    resp = client.post("/api/chat", json={
        "messages": [],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
    })
    assert resp.status_code == 503
    data = resp.get_json()
    assert "error" in data


# ---------------------------------------------------------------------------
# Modo general_qa (mode="general_qa", sin volume_id)
# ---------------------------------------------------------------------------

def test_chat_general_qa_mode_routes_to_general_qa_llm(client, monkeypatch):
    """Con mode='general_qa', la ruta llama a call_general_qa_llm, no a call_llm."""
    monkeypatch.setattr("routes.chat.HF_API_KEY", "fake-key")
    called = {}
    def fake_general_qa(messages, volume_id=None):
        called["fn"] = "general_qa"
        return {
            "message": "El T2 resalta el líquido cefalorraquídeo.",
            "options": [],
            "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
            "volume_id": None,
            "approximated": False,
            "approximation_note": None,
            "restart_wizard": False,
        }
    def should_not_be_called(msgs, params):
        called["fn"] = "wizard"
        return {}
    monkeypatch.setattr("routes.chat.call_llm", should_not_be_called)
    monkeypatch.setattr("routes.chat.call_general_qa_llm", fake_general_qa)
    resp = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "¿qué es T2?"}],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
        "mode": "general_qa",
    })
    assert resp.status_code == 200
    assert called.get("fn") == "general_qa"





def test_chat_general_qa_response_structure(client, monkeypatch):
    """La respuesta en modo general_qa tiene los campos esperados."""
    monkeypatch.setattr("routes.chat.HF_API_KEY", "fake-key")
    monkeypatch.setattr("routes.chat.call_general_qa_llm", lambda msgs, volume_id=None: {
        "message": "El T2 resalta el líquido cefalorraquídeo.",
        "options": [],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
        "volume_id": None,
        "approximated": False,
        "approximation_note": None,
        "restart_wizard": False,
    })
    resp = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "¿qué es T2?"}],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
        "mode": "general_qa",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["volume_id"] is None
    assert data["restart_wizard"] is False
    assert "restart_wizard" in data
    assert isinstance(data["message"], str)


def test_chat_general_qa_restart_wizard_true_propagates(client, monkeypatch):
    """restart_wizard=True del servicio se propaga al cliente en modo general_qa."""
    monkeypatch.setattr("routes.chat.HF_API_KEY", "fake-key")
    monkeypatch.setattr("routes.chat.call_general_qa_llm", lambda msgs, volume_id=None: {
        "message": "Claro, vamos a buscar una imagen.",
        "options": [],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
        "volume_id": None,
        "approximated": False,
        "approximation_note": None,
        "restart_wizard": True,
    })
    resp = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "quiero buscar una imagen"}],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
        "mode": "general_qa",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["restart_wizard"] is True


def test_chat_general_qa_runtime_error_returns_503(client, monkeypatch):
    """Un RuntimeError en call_general_qa_llm devuelve 503."""
    monkeypatch.setattr("routes.chat.HF_API_KEY", "fake-key")
    monkeypatch.setattr("routes.chat.call_general_qa_llm",
                        lambda msgs, volume_id=None: (_ for _ in ()).throw(RuntimeError("timeout")))
    resp = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "¿qué es T2?"}],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
        "mode": "general_qa",
    })
    assert resp.status_code == 503
    assert "error" in resp.get_json()


def test_chat_general_qa_mode_takes_priority_over_volume_id(client, monkeypatch):
    """mode='general_qa' tiene prioridad sobre volume_id: usa general_qa con volume_id como contexto."""
    monkeypatch.setattr("routes.chat.HF_API_KEY", "fake-key")
    called = {}
    def fake_general_qa(messages, volume_id=None):
        called.update({"fn": "general_qa", "vid": volume_id})
        return {"message": "resp", "options": [], "resolved_params": {}, "volume_id": None,
                "approximated": False, "approximation_note": None, "restart_wizard": False}
    monkeypatch.setattr("routes.chat.call_general_qa_llm", fake_general_qa)
    monkeypatch.setattr("routes.chat.call_qa_llm", lambda *a, **kw: called.update({"fn": "qa_llm"}) or {})
    client.post("/api/chat", json={
        "messages": [],
        "resolved_params": {"class": "ms", "modality": "T2", "noise": "3", "rf": "20"},
        "volume_id": "ms_t2_pn3_rf20",
        "mode": "general_qa",
    })
    assert called.get("fn") == "general_qa"
    assert called.get("vid") == "ms_t2_pn3_rf20"  # volume_id llega como contexto


def test_chat_volume_id_without_mode_routes_to_qa_llm(client, monkeypatch):
    """Sin mode, volume_id sigue enrutando a call_qa_llm como antes."""
    monkeypatch.setattr("routes.chat.HF_API_KEY", "fake-key")
    called = {}
    monkeypatch.setattr("routes.chat.call_qa_llm", lambda msgs, vid, params: (
        called.update({"fn": "qa_llm"}) or {
            "message": "resp", "options": [], "resolved_params": {},
            "volume_id": "ms_t2_pn3_rf20", "approximated": False,
            "approximation_note": None, "restart_wizard": False,
        }
    ))
    client.post("/api/chat", json={
        "messages": [],
        "resolved_params": {"class": "ms", "modality": "T2", "noise": "3", "rf": "20"},
        "volume_id": "ms_t2_pn3_rf20",
    })
    assert called.get("fn") == "qa_llm"


def test_chat_mode_unknown_falls_back_to_wizard(client, monkeypatch):
    """Un valor de mode desconocido cae en el flujo wizard (rama else)."""
    monkeypatch.setattr("routes.chat.HF_API_KEY", "fake-key")
    called = {}
    monkeypatch.setattr("routes.chat.call_llm", lambda msgs, params: (
        called.update({"fn": "wizard"}) or {
            "message": "¿Qué tipo?", "options": [], "resolved_params": {},
            "volume_id": None, "approximated": False, "approximation_note": None,
        }
    ))
    client.post("/api/chat", json={
        "messages": [],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
        "mode": "invented_mode",
    })
    assert called.get("fn") == "wizard"


# ---------------------------------------------------------------------------
# Resolución de volumen desde general_qa
# ---------------------------------------------------------------------------

def test_chat_general_qa_returns_volume_id_when_resolved(client, monkeypatch):
    """En modo general_qa, si el servicio resuelve un volumen, volume_id llega al cliente."""
    monkeypatch.setattr("routes.chat.HF_API_KEY", "fake-key")
    monkeypatch.setattr("routes.chat.call_general_qa_llm", lambda msgs, volume_id=None: {
        "message": "La imagen de esclerosis en T2 ya está cargada en el visor.",
        "options": [],
        "resolved_params": {"class": "ms", "modality": "T2", "noise": "0", "rf": "0"},
        "volume_id": "ms_t2_pn0_rf0",
        "approximated": True,
        "approximation_note": "Se asumió ruido 0% y RF 0% por defecto.",
        "restart_wizard": False,
    })
    resp = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "quiero ver una imagen de esclerosis en T2"}],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
        "mode": "general_qa",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["volume_id"] == "ms_t2_pn0_rf0"
    assert data["restart_wizard"] is False
    assert data["approximated"] is True
    assert data["approximation_note"] is not None
    assert data["resolved_params"]["class"] == "ms"


def test_chat_general_qa_no_restart_wizard_when_volume_resolved(client, monkeypatch):
    """Cuando general_qa resuelve un volumen, restart_wizard siempre es False."""
    monkeypatch.setattr("routes.chat.HF_API_KEY", "fake-key")
    monkeypatch.setattr("routes.chat.call_general_qa_llm", lambda msgs, volume_id=None: {
        "message": "Imagen cargada.",
        "options": [],
        "resolved_params": {"class": "normal", "modality": "T1", "noise": "0", "rf": "0"},
        "volume_id": "normal_t1_pn0_rf0",
        "approximated": False,
        "approximation_note": None,
        "restart_wizard": False,
    })
    resp = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "muéstrame un cerebro normal en T1"}],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
        "mode": "general_qa",
    })
    data = resp.get_json()
    assert data["restart_wizard"] is False
    assert data["volume_id"] == "normal_t1_pn0_rf0"
