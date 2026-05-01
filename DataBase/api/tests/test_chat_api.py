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
