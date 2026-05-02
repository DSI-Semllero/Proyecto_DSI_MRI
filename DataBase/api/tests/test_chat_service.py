import pytest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from services.chat_service import approximate_params, build_volume_id, VALID_PARAMS

def test_approximate_params_all_valid():
    params = {"class": "normal", "modality": "T2", "noise": "3", "rf": "20"}
    result, approximated, note = approximate_params(params)
    assert result == params
    assert approximated is False
    assert note is None

def test_approximate_noise_out_of_range_high():
    params = {"class": "normal", "modality": "T1", "noise": "15", "rf": "0"}
    result, approximated, note = approximate_params(params)
    assert result["noise"] == "9"
    assert approximated is True
    assert "9" in note

def test_approximate_noise_out_of_range_low():
    params = {"class": "normal", "modality": "T1", "noise": "-1", "rf": "0"}
    result, approximated, note = approximate_params(params)
    assert result["noise"] == "0"
    assert approximated is True

def test_approximate_rf_out_of_range():
    params = {"class": "ms", "modality": "PD", "noise": "5", "rf": "60"}
    result, approximated, note = approximate_params(params)
    assert result["rf"] == "40"
    assert approximated is True

def test_approximate_noise_non_numeric():
    params = {"class": "normal", "modality": "T1", "noise": "abc", "rf": "0"}
    result, approximated, note = approximate_params(params)
    assert result["noise"] == "0"
    assert approximated is True
    assert "abc" in note  # note must reference the original invalid value

def test_approximate_rf_non_numeric():
    params = {"class": "ms", "modality": "T2", "noise": "3", "rf": "mucho"}
    result, approximated, note = approximate_params(params)
    assert result["rf"] == "0"
    assert approximated is True
    assert "mucho" in note

def test_approximate_invalid_class_sets_none_and_approximated():
    params = {"class": "unknown", "modality": "T1", "noise": "0", "rf": "0"}
    result, approximated, note = approximate_params(params)
    assert result["class"] is None
    assert approximated is True
    assert note is not None

def test_approximate_invalid_modality_sets_none_and_approximated():
    params = {"class": "normal", "modality": "FLAIR", "noise": "0", "rf": "0"}
    result, approximated, note = approximate_params(params)
    assert result["modality"] is None
    assert approximated is True
    assert note is not None

def test_build_volume_id():
    params = {"class": "normal", "modality": "T2", "noise": "3", "rf": "20"}
    assert build_volume_id(params) == "normal_t2_pn3_rf20"

def test_build_volume_id_ms():
    params = {"class": "ms", "modality": "PD", "noise": "9", "rf": "40"}
    assert build_volume_id(params) == "ms_pd_pn9_rf40"


def test_call_qa_llm_restart_wizard_false_when_no_marker(monkeypatch):
    """call_qa_llm retorna restart_wizard=False cuando el LLM no incluye [RESTART_WIZARD]."""
    monkeypatch.setattr("services.chat_service.HF_API_KEY", "fake-key")
    monkeypatch.setattr("services.chat_service.requests.post", lambda *a, **kw: type("R", (), {
        "raise_for_status": lambda self: None,
        "json": lambda self: {"choices": [{"message": {"content": "El ruido gaussiano simula artefactos."}}]},
    })())
    from services.chat_service import call_qa_llm
    result = call_qa_llm(
        [{"role": "user", "content": "¿qué es el ruido?"}],
        "ms_t2_pn3_rf20",
        {"class": "ms", "modality": "T2", "noise": "3", "rf": "20"},
    )
    assert result["restart_wizard"] is False
    assert "[RESTART_WIZARD]" not in result["message"]


def test_call_qa_llm_restart_wizard_true_when_marker_at_end(monkeypatch):
    """call_qa_llm retorna restart_wizard=True y elimina el marcador cuando el LLM lo incluye."""
    monkeypatch.setattr("services.chat_service.HF_API_KEY", "fake-key")
    monkeypatch.setattr("services.chat_service.requests.post", lambda *a, **kw: type("R", (), {
        "raise_for_status": lambda self: None,
        "json": lambda self: {"choices": [{"message": {"content": "Claro, vamos a elegir otro volumen. [RESTART_WIZARD]"}}]},
    })())
    from services.chat_service import call_qa_llm
    result = call_qa_llm(
        [{"role": "user", "content": "quiero ver otro volumen"}],
        "ms_t2_pn3_rf20",
        {"class": "ms", "modality": "T2", "noise": "3", "rf": "20"},
    )
    assert result["restart_wizard"] is True
    assert "[RESTART_WIZARD]" not in result["message"]
    assert result["message"] == "Claro, vamos a elegir otro volumen."


def test_call_qa_llm_marker_not_in_middle_does_not_trigger_restart(monkeypatch):
    """Si el marcador está en el medio (no al final), restart_wizard es False (endswith)."""
    monkeypatch.setattr("services.chat_service.HF_API_KEY", "fake-key")
    monkeypatch.setattr("services.chat_service.requests.post", lambda *a, **kw: type("R", (), {
        "raise_for_status": lambda self: None,
        "json": lambda self: {"choices": [{"message": {"content": "[RESTART_WIZARD] algo más de texto"}}]},
    })())
    from services.chat_service import call_qa_llm
    result = call_qa_llm(
        [{"role": "user", "content": "test"}],
        "normal_t1_pn0_rf0",
        {"class": "normal", "modality": "T1", "noise": "0", "rf": "0"},
    )
    assert result["restart_wizard"] is False
