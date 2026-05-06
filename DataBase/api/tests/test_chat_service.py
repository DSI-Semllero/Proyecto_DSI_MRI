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
    call_count = [0]
    def raise_on_second(*a, **kw):
        call_count[0] += 1
        if call_count[0] == 1:
            # primera llamada (extracción): fallo silencioso
            raise _requests.exceptions.ConnectionError("timeout")
        raise _requests.exceptions.ConnectionError("timeout")
    monkeypatch.setattr("services.chat_service.requests.post", raise_on_second)
    from services.chat_service import call_general_qa_llm
    with pytest.raises(RuntimeError):
        call_general_qa_llm([{"role": "user", "content": "test"}])


# ─────────────────────────────────────────────────────────────────────────────
# Tests: _resolve_volume_from_intent
# ─────────────────────────────────────────────────────────────────────────────

def _fake_volumes():
    return [
        {"volume_id": "normal_t1_pn0_rf0",  "class": "normal", "modality": "T1", "noise": "0", "rf": "0"},
        {"volume_id": "normal_t2_pn0_rf0",  "class": "normal", "modality": "T2", "noise": "0", "rf": "0"},
        {"volume_id": "ms_t1_pn0_rf0",      "class": "ms",     "modality": "T1", "noise": "0", "rf": "0"},
        {"volume_id": "ms_t2_pn0_rf0",      "class": "ms",     "modality": "T2", "noise": "0", "rf": "0"},
        {"volume_id": "ms_t1_pn9_rf40",     "class": "ms",     "modality": "T1", "noise": "9", "rf": "40"},
        {"volume_id": "ms_t2_pn3_rf20",     "class": "ms",     "modality": "T2", "noise": "3", "rf": "20"},
    ]


def test_resolve_volume_full_params_exact_match(monkeypatch):
    """Con 4 parámetros completos y válidos, retorna el volume_id exacto."""
    import services.index_service as idx
    monkeypatch.setattr(idx, "load_all_volumes", _fake_volumes)
    from services.chat_service import _resolve_volume_from_intent, EMPTY_PARAMS
    vid, params, was_approx, note, missing = _resolve_volume_from_intent(
        {"class": "ms", "modality": "T2", "noise": "3", "rf": "20"},
        dict(EMPTY_PARAMS),
    )
    assert vid == "ms_t2_pn3_rf20"
    assert missing == []


def test_resolve_volume_applies_defaults_for_missing_noise_rf(monkeypatch):
    """Noise y rf nulos → se aplican defaults, was_approx=True."""
    import services.index_service as idx
    monkeypatch.setattr(idx, "load_all_volumes", _fake_volumes)
    from services.chat_service import _resolve_volume_from_intent, EMPTY_PARAMS
    vid, params, was_approx, note, missing = _resolve_volume_from_intent(
        {"class": "ms", "modality": "T1", "noise": None, "rf": None},
        dict(EMPTY_PARAMS),
    )
    assert vid == "ms_t1_pn0_rf0"
    assert was_approx is True
    assert note is not None
    assert missing == []


def test_resolve_volume_all_defaults_when_no_params(monkeypatch):
    """Sin ningún parámetro → se usan todos los defaults → normal_t1_pn0_rf0."""
    import services.index_service as idx
    monkeypatch.setattr(idx, "load_all_volumes", _fake_volumes)
    from services.chat_service import _resolve_volume_from_intent, EMPTY_PARAMS
    vid, params, was_approx, note, missing = _resolve_volume_from_intent(
        dict(EMPTY_PARAMS), dict(EMPTY_PARAMS),
    )
    assert vid == "normal_t1_pn0_rf0"
    assert was_approx is True
    assert missing == []


def test_resolve_volume_fallback_cascade_when_exact_not_found(monkeypatch):
    """Si el volumen exacto no existe, el fallback encuentra el más cercano."""
    import services.index_service as idx
    # Catálogo sin ms_t2_pn7_rf20 pero con ms_t2_pn0_rf0
    monkeypatch.setattr(idx, "load_all_volumes", lambda: [
        {"volume_id": "ms_t2_pn0_rf0", "class": "ms", "modality": "T2", "noise": "0", "rf": "0"},
    ])
    from services.chat_service import _resolve_volume_from_intent, EMPTY_PARAMS
    vid, params, was_approx, note, missing = _resolve_volume_from_intent(
        {"class": "ms", "modality": "T2", "noise": "7", "rf": "20"},
        dict(EMPTY_PARAMS),
    )
    assert vid == "ms_t2_pn0_rf0"
    assert was_approx is True
    assert missing == []


def test_resolve_volume_history_params_merged_with_llm(monkeypatch):
    """Los params del historial y del LLM se fusionan, el LLM tiene prioridad."""
    import services.index_service as idx
    monkeypatch.setattr(idx, "load_all_volumes", _fake_volumes)
    from services.chat_service import _resolve_volume_from_intent
    # historial dice class=normal, LLM dice class=ms → ms gana
    vid, params, *_ = _resolve_volume_from_intent(
        {"class": "ms", "modality": "T2", "noise": "0", "rf": "0"},
        {"class": "normal", "modality": None, "noise": None, "rf": None},
    )
    assert vid == "ms_t2_pn0_rf0"
    assert params["class"] == "ms"


# ─────────────────────────────────────────────────────────────────────────────
# Tests: _call_intent_extraction_llm
# ─────────────────────────────────────────────────────────────────────────────

def _make_two_call_mock(intent_json: str, answer_text: str):
    """Mock que retorna intent_json en la 1ª llamada y answer_text en la 2ª."""
    calls = []

    class FakeResp:
        ok = True
        status_code = 200
        text = "ok"

        def __init__(self, content):
            self._content = content

        def raise_for_status(self):
            pass

        def json(self):
            return {"choices": [{"message": {"content": self._content}}]}

    def fake_post(*args, **kwargs):
        calls.append(True)
        return FakeResp(intent_json if len(calls) == 1 else answer_text)

    return fake_post, calls


def test_intent_extraction_failure_is_silent(monkeypatch):
    """Si la 1ª llamada LLM falla, retorna (False, EMPTY_PARAMS) sin excepción."""
    import requests as _req
    monkeypatch.setattr("services.chat_service.HF_API_KEY", "fake-key")
    call_count = [0]

    class FakeOkResp:
        ok = True; status_code = 200; text = "ok"
        def raise_for_status(self): pass
        def json(self): return {"choices": [{"message": {"content": "Respuesta MRI."}}]}

    def conditional(*a, **kw):
        call_count[0] += 1
        if call_count[0] == 1:
            raise _req.exceptions.ConnectionError("timeout")
        return FakeOkResp()

    monkeypatch.setattr("services.chat_service.requests.post", conditional)
    from services.chat_service import call_general_qa_llm
    result = call_general_qa_llm([{"role": "user", "content": "¿qué es T2?"}])
    assert result["volume_id"] is None
    assert result["restart_wizard"] is False


# ─────────────────────────────────────────────────────────────────────────────
# Tests: call_general_qa_llm con resolución de volumen
# ─────────────────────────────────────────────────────────────────────────────

def test_general_qa_intent_resolves_volume(monkeypatch):
    """Cuando el LLM detecta intención y el volumen existe, retorna volume_id y mensaje determinístico."""
    import services.index_service as idx
    monkeypatch.setattr(idx, "load_all_volumes", _fake_volumes)
    monkeypatch.setattr("services.chat_service.HF_API_KEY", "fake-key")
    intent_json = '{"intent_view": true, "params": {"class": "ms", "modality": "T2", "noise": null, "rf": null}}'
    # Solo 1 llamada LLM (extracción): cuando se resuelve volumen no hay 2ª llamada
    fake_post, calls = _make_two_call_mock(intent_json, "")
    monkeypatch.setattr("services.chat_service.requests.post", fake_post)
    from services.chat_service import call_general_qa_llm
    result = call_general_qa_llm([{"role": "user", "content": "muéstrame una imagen de esclerosis en T2"}])
    assert result["volume_id"] == "ms_t2_pn0_rf0"
    assert result["restart_wizard"] is False
    assert result["resolved_params"]["class"] == "ms"
    assert result["resolved_params"]["modality"] == "T2"
    assert result["approximated"] is True  # defaults aplicados para noise/rf
    assert len(calls) == 1  # solo 1 llamada LLM
    assert "ms_t2_pn0_rf0" in result["message"]  # mensaje determinístico incluye el ID


def test_general_qa_no_intent_returns_no_volume_id(monkeypatch):
    """Sin intención de ver imagen, volume_id es None y no hay regresión."""
    monkeypatch.setattr("services.chat_service.HF_API_KEY", "fake-key")
    intent_json = '{"intent_view": false, "params": {"class": null, "modality": null, "noise": null, "rf": null}}'
    fake_post, _ = _make_two_call_mock(intent_json, "El T2 resalta el líquido cefalorraquídeo.")
    monkeypatch.setattr("services.chat_service.requests.post", fake_post)
    from services.chat_service import call_general_qa_llm
    result = call_general_qa_llm([{"role": "user", "content": "¿qué es T2?"}])
    assert result["volume_id"] is None
    assert result["restart_wizard"] is False
    assert isinstance(result["message"], str)


def test_general_qa_superlative_most_sick_resolves_ms_high_noise(monkeypatch):
    """'imagen más enferma' → class=ms, noise=9, rf=40. Mensaje determinístico sin 2ª llamada LLM."""
    import services.index_service as idx
    monkeypatch.setattr(idx, "load_all_volumes", lambda: [
        {"volume_id": "ms_t1_pn9_rf40", "class": "ms", "modality": "T1", "noise": "9", "rf": "40"},
    ])
    monkeypatch.setattr("services.chat_service.HF_API_KEY", "fake-key")
    intent_json = '{"intent_view": true, "params": {"class": "ms", "modality": null, "noise": "9", "rf": "40"}}'
    fake_post, calls = _make_two_call_mock(intent_json, "")
    monkeypatch.setattr("services.chat_service.requests.post", fake_post)
    from services.chat_service import call_general_qa_llm
    result = call_general_qa_llm(
        [{"role": "user", "content": "¿cuál es la imagen más enferma de esclerosis que tienes?"}]
    )
    assert result["volume_id"] == "ms_t1_pn9_rf40"
    assert result["resolved_params"]["class"] == "ms"
    assert result["resolved_params"]["noise"] == "9"
    assert result["resolved_params"]["rf"] == "40"
    assert result["restart_wizard"] is False
    assert len(calls) == 1  # solo 1 llamada LLM
    assert "ms_t1_pn9_rf40" in result["message"]


def test_general_qa_restart_wizard_still_works_when_no_intent(monkeypatch):
    """[RESTART_WIZARD] sigue funcionando cuando no hay intención de ver imagen."""
    monkeypatch.setattr("services.chat_service.HF_API_KEY", "fake-key")
    intent_json = '{"intent_view": false, "params": {"class": null, "modality": null, "noise": null, "rf": null}}'
    fake_post, _ = _make_two_call_mock(
        intent_json,
        "Vamos a buscar una imagen para ti. [RESTART_WIZARD]",
    )
    monkeypatch.setattr("services.chat_service.requests.post", fake_post)
    from services.chat_service import call_general_qa_llm
    result = call_general_qa_llm([{"role": "user", "content": "quiero ver una imagen"}])
    assert result["restart_wizard"] is True
    assert "[RESTART_WIZARD]" not in result["message"]
    assert result["volume_id"] is None


# ─────────────────────────────────────────────────────────────────────────────
# Tests: gaps identificados en auditoría de cobertura
# ─────────────────────────────────────────────────────────────────────────────

def test_call_qa_llm_runtime_error_on_network_failure(monkeypatch):
    """call_qa_llm relanza RuntimeError cuando la red falla."""
    import requests as _req
    monkeypatch.setattr("services.chat_service.HF_API_KEY", "fake-key")
    monkeypatch.setattr("services.chat_service.requests.post",
                        lambda *a, **kw: (_ for _ in ()).throw(_req.exceptions.ConnectionError("timeout")))
    from services.chat_service import call_qa_llm
    with pytest.raises(RuntimeError):
        call_qa_llm(
            [{"role": "user", "content": "¿qué modalidad es?"}],
            "ms_t2_pn3_rf20",
            {"class": "ms", "modality": "T2", "noise": "3", "rf": "20"},
        )


def test_general_qa_volume_resolved_never_sets_restart_wizard(monkeypatch):
    """G7: cuando se resuelve un volumen, restart_wizard es siempre False."""
    import services.index_service as idx
    monkeypatch.setattr(idx, "load_all_volumes", _fake_volumes)
    monkeypatch.setattr("services.chat_service.HF_API_KEY", "fake-key")
    # Incluso si el LLM conversacional emitiera [RESTART_WIZARD], debe ignorarse
    intent_json = '{"intent_view": true, "params": {"class": "normal", "modality": "T1", "noise": "0", "rf": "0"}}'
    fake_post, _ = _make_two_call_mock(intent_json, "ignored [RESTART_WIZARD]")
    monkeypatch.setattr("services.chat_service.requests.post", fake_post)
    from services.chat_service import call_general_qa_llm
    result = call_general_qa_llm([{"role": "user", "content": "dame un cerebro normal"}])
    assert result["volume_id"] == "normal_t1_pn0_rf0"
    assert result["restart_wizard"] is False


def test_general_qa_intent_true_but_no_candidate_returns_no_volume_id(monkeypatch):
    """G3: intent=true pero catálogo vacío → volume_id=None, missing_keys no vacío."""
    import services.index_service as idx
    monkeypatch.setattr(idx, "load_all_volumes", lambda: [])  # catálogo vacío
    monkeypatch.setattr("services.chat_service.HF_API_KEY", "fake-key")
    intent_json = '{"intent_view": true, "params": {"class": "ms", "modality": "T2", "noise": null, "rf": null}}'
    fake_post, _ = _make_two_call_mock(intent_json, "Necesito más información.")
    monkeypatch.setattr("services.chat_service.requests.post", fake_post)
    from services.chat_service import call_general_qa_llm
    result = call_general_qa_llm([{"role": "user", "content": "quiero ver una imagen de MS"}])
    assert result["volume_id"] is None
    assert result["restart_wizard"] is False


def test_intent_extraction_invalid_json_is_silent(monkeypatch):
    """IE2: JSON malformado en la 1ª llamada → fallo silencioso (False, EMPTY_PARAMS)."""
    monkeypatch.setattr("services.chat_service.HF_API_KEY", "fake-key")
    call_count = [0]

    class FakeResp:
        ok = True; status_code = 200; text = "ok"
        def raise_for_status(self): pass
        def json(self):
            call_count[0] += 1
            if call_count[0] == 1:
                return {"choices": [{"message": {"content": "esto no es json {"}}]}
            return {"choices": [{"message": {"content": "Respuesta MRI."}}]}

    monkeypatch.setattr("services.chat_service.requests.post", lambda *a, **kw: FakeResp())
    from services.chat_service import call_general_qa_llm
    result = call_general_qa_llm([{"role": "user", "content": "¿qué es T1?"}])
    assert result["volume_id"] is None
    assert result["restart_wizard"] is False


def test_intent_extraction_invalid_param_values_are_nullified(monkeypatch):
    """IE4: parámetros fuera de VALID_PARAMS en JSON de intención → nullificados."""
    import services.index_service as idx
    monkeypatch.setattr(idx, "load_all_volumes", _fake_volumes)
    monkeypatch.setattr("services.chat_service.HF_API_KEY", "fake-key")
    # LLM retorna clase inválida y modality válida
    intent_json = '{"intent_view": true, "params": {"class": "tumor", "modality": "T1", "noise": null, "rf": null}}'
    fake_post, _ = _make_two_call_mock(intent_json, "")
    monkeypatch.setattr("services.chat_service.requests.post", fake_post)
    from services.chat_service import call_general_qa_llm
    result = call_general_qa_llm([{"role": "user", "content": "muéstrame un tumor cerebral"}])
    # class="tumor" es inválido → se nulifíca → default "normal"
    assert result["volume_id"] is not None
    assert result["resolved_params"]["class"] == "normal"  # default aplicado
    assert result["resolved_params"]["modality"] == "T1"   # válido, se preserva
