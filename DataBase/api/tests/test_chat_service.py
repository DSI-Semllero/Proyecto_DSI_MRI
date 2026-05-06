import pytest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from services.chat_service import (
    approximate_params, build_volume_id, VALID_PARAMS, EMPTY_PARAMS,
    _is_descriptive_message,
)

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


def _fake_qa_post(content):
    """Mock de requests.post para call_qa_llm (incluye atributo .ok)."""
    class FakeResp:
        ok = True
        status_code = 200
        text = content
        def raise_for_status(self): pass
        def json(self): return {"choices": [{"message": {"content": content}}]}
    return lambda *a, **kw: FakeResp()


def test_call_qa_llm_restart_wizard_false_when_no_marker(monkeypatch):
    """call_qa_llm retorna restart_wizard=False cuando el LLM no incluye [RESTART_WIZARD]."""
    monkeypatch.setattr("services.chat_service.HF_API_KEY", "fake-key")
    monkeypatch.setattr("services.chat_service.requests.post",
                        _fake_qa_post("El ruido gaussiano simula artefactos."))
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
    monkeypatch.setattr("services.chat_service.requests.post",
                        _fake_qa_post("Claro, vamos a elegir otro volumen. [RESTART_WIZARD]"))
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
    monkeypatch.setattr("services.chat_service.requests.post",
                        _fake_qa_post("[RESTART_WIZARD] algo más de texto"))
    from services.chat_service import call_qa_llm
    result = call_qa_llm(
        [{"role": "user", "content": "test"}],
        "normal_t1_pn0_rf0",
        {"class": "normal", "modality": "T1", "noise": "0", "rf": "0"},
    )
    assert result["restart_wizard"] is False


# ---------------------------------------------------------------------------
# _is_descriptive_message
# ---------------------------------------------------------------------------

def test_is_descriptive_direct_param_value():
    """Una sola palabra que es un valor de parámetro no es descriptiva."""
    assert _is_descriptive_message("ms") is False
    assert _is_descriptive_message("T1") is False
    assert _is_descriptive_message("normal") is False
    assert _is_descriptive_message("0") is False

def test_is_descriptive_question_mark():
    """Cualquier mensaje con '?' es descriptivo, sin importar la longitud."""
    assert _is_descriptive_message("¿qué es T2?") is True
    assert _is_descriptive_message("?") is True

def test_is_descriptive_long_description():
    """Una frase larga y descriptiva (≥3 palabras significativas) es descriptiva."""
    assert _is_descriptive_message("una imagen de alguien bien enfermo de ms") is True
    assert _is_descriptive_message("quiero ver el cerebro con esclerosis múltiple grave") is True

def test_is_descriptive_generic_words_only():
    """Solo palabras genéricas (imagen, resonancia…) no disparan descriptivo."""
    assert _is_descriptive_message("imagen resonancia mri") is False

def test_is_descriptive_two_meaningful_words_no_question():
    """Dos palabras significativas sin '?' no alcanzan el umbral (≥3)."""
    assert _is_descriptive_message("MS tiene lesiones") is False


# ---------------------------------------------------------------------------
# call_general_qa_llm — marcador [RESTART_WIZARD]
# ---------------------------------------------------------------------------

def _fake_post(content):
    """Genera un mock de requests.post que devuelve el content dado."""
    class FakeResp:
        ok = True
        status_code = 200
        text = content
        def raise_for_status(self): pass
        def json(self): return {"choices": [{"message": {"content": content}}]}
    return lambda *a, **kw: FakeResp()


def test_call_general_qa_llm_no_marker(monkeypatch):
    """Sin marcador, restart_wizard=False y el mensaje se retorna tal cual."""
    monkeypatch.setattr("services.chat_service.HF_API_KEY", "fake-key")
    monkeypatch.setattr("services.chat_service.requests.post",
                        _fake_post("El T2 resalta el líquido cefalorraquídeo."))
    from services.chat_service import call_general_qa_llm
    result = call_general_qa_llm([{"role": "user", "content": "¿qué es T2?"}])
    assert result["restart_wizard"] is False
    assert "[RESTART_WIZARD]" not in result["message"]
    assert "T2" in result["message"]


def test_call_general_qa_llm_marker_at_end(monkeypatch):
    """Con marcador al final, restart_wizard=True y el marcador se elimina del mensaje."""
    monkeypatch.setattr("services.chat_service.HF_API_KEY", "fake-key")
    monkeypatch.setattr("services.chat_service.requests.post",
                        _fake_post("Claro, vamos a buscar una imagen. [RESTART_WIZARD]"))
    from services.chat_service import call_general_qa_llm
    result = call_general_qa_llm([{"role": "user", "content": "quiero buscar una imagen"}])
    assert result["restart_wizard"] is True
    assert "[RESTART_WIZARD]" not in result["message"]
    assert result["message"] == "Claro, vamos a buscar una imagen."


def test_call_general_qa_llm_marker_in_middle_no_restart(monkeypatch):
    """Marcador en el medio (no al final) → restart_wizard=False."""
    monkeypatch.setattr("services.chat_service.HF_API_KEY", "fake-key")
    monkeypatch.setattr("services.chat_service.requests.post",
                        _fake_post("[RESTART_WIZARD] aquí hay más texto"))
    from services.chat_service import call_general_qa_llm
    result = call_general_qa_llm([{"role": "user", "content": "test"}])
    assert result["restart_wizard"] is False


def test_call_general_qa_llm_returns_empty_params_and_no_volume_id(monkeypatch):
    """La respuesta siempre trae resolved_params=EMPTY_PARAMS y volume_id=None."""
    monkeypatch.setattr("services.chat_service.HF_API_KEY", "fake-key")
    monkeypatch.setattr("services.chat_service.requests.post",
                        _fake_post("Respuesta sobre MRI."))
    from services.chat_service import call_general_qa_llm
    result = call_general_qa_llm([{"role": "user", "content": "¿qué es MRI?"}])
    assert result["resolved_params"] == EMPTY_PARAMS
    assert result["volume_id"] is None


def test_call_llm_aside_message_key_always_present(monkeypatch):
    """call_llm siempre incluye la clave 'aside_message' en su respuesta."""
    monkeypatch.setattr("services.chat_service.HF_API_KEY", "fake-key")
    monkeypatch.setattr("services.chat_service.requests.post", _fake_post(
        '{"message":"¿Qué tipo?","options":["normal","ms"],'
        '"resolved_params":{"class":null,"modality":null,"noise":null,"rf":null},'
        '"volume_id":null,"approximated":false,"approximation_note":null}'
    ))
    from services.chat_service import call_llm
    result = call_llm([], {"class": None, "modality": None, "noise": None, "rf": None})
    assert "aside_message" in result


def test_call_llm_aside_message_none_for_direct_param_selection(monkeypatch):
    """Para una selección directa de parámetro ('ms'), aside_message es None."""
    monkeypatch.setattr("services.chat_service.HF_API_KEY", "fake-key")
    monkeypatch.setattr("services.chat_service.requests.post", _fake_post(
        '{"message":"¿Qué modalidad?","options":["T1","T2","PD"],'
        '"resolved_params":{"class":"ms","modality":null,"noise":null,"rf":null},'
        '"volume_id":null,"approximated":false,"approximation_note":null}'
    ))
    from services.chat_service import call_llm
    result = call_llm(
        [{"role": "user", "content": "ms"}],
        {"class": None, "modality": None, "noise": None, "rf": None},
    )
    assert result["aside_message"] is None


def test_call_llm_aside_message_none_when_volume_found(monkeypatch):
    """Cuando se resuelven los 4 params, aside_message se descarta (None)."""
    monkeypatch.setattr("services.chat_service.HF_API_KEY", "fake-key")
    # El LLM retorna los 4 params completos → se construye volume_id
    monkeypatch.setattr("services.chat_service.requests.post", _fake_post(
        '{"message":"ok","options":[],'
        '"resolved_params":{"class":"ms","modality":"T2","noise":"3","rf":"20"},'
        '"volume_id":null,"approximated":false,"approximation_note":null}'
    ))
    from services.chat_service import call_llm
    result = call_llm(
        [{"role": "user", "content": "ms T2 3 20"}],
        {"class": None, "modality": None, "noise": None, "rf": None},
    )
    assert result["volume_id"] == "ms_t2_pn3_rf20"
    assert result["aside_message"] is None


def test_call_general_qa_llm_runtime_error_on_bad_response(monkeypatch):
    """Una excepción de red en call_general_qa_llm se relanza como RuntimeError."""
    import requests as _requests
    monkeypatch.setattr("services.chat_service.HF_API_KEY", "fake-key")
    def raise_connection_error(*a, **kw):
        raise _requests.exceptions.ConnectionError("timeout")
    monkeypatch.setattr("services.chat_service.requests.post", raise_connection_error)
    from services.chat_service import call_general_qa_llm
    with pytest.raises(RuntimeError):
        call_general_qa_llm([{"role": "user", "content": "test"}])
