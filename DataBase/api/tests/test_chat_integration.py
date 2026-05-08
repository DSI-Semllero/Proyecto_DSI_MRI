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


def test_integration_wizard_dos_parametros_en_un_mensaje(client):
    """El wizard extrae correctamente dos parámetros dados en un solo mensaje."""
    messages = [
        {"role": "user", "content": "esclerosis múltiple con modalidad T2"},
    ]
    resp = client.post("/api/chat", json={
        "messages": messages,
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["volume_id"] is None
    assert data["resolved_params"]["class"] == "ms"
    assert data["resolved_params"]["modality"] == "T2"


def test_integration_wizard_valor_invalido_se_aproxima(client):
    """El wizard aproxima un valor de ruido no exacto pasado via resolved_params."""
    # "4" no está en los sinónimos del wizard, pero si llega en resolved_params
    # la función approximate_params() lo aproxima al más cercano (3 o 5).
    resp = client.post("/api/chat", json={
        "messages": [],
        "resolved_params": {"class": "ms", "modality": "T1", "noise": "4", "rf": "0"},
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["volume_id"] in ("ms_t1_pn3_rf0", "ms_t1_pn5_rf0")
    assert data["resolved_params"]["noise"] in ("3", "5")


def test_integration_wizard_sinonimos(client):
    """El wizard reconoce sinónimos: 'densidad de protones' → PD, 'sin ruido' → 0."""
    messages = [
        {"role": "user", "content": "cerebro sano"},
        {"role": "assistant", "content": "¿Qué modalidad?"},
        {"role": "user", "content": "densidad de protones"},
        {"role": "assistant", "content": "¿Nivel de ruido?"},
        {"role": "user", "content": "sin ruido"},
        {"role": "assistant", "content": "¿Nivel de inhomogeneidad RF?"},
        {"role": "user", "content": "0"},
    ]
    resp = client.post("/api/chat", json={
        "messages": messages,
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["volume_id"] == "normal_pd_pn0_rf0"


# ---------------------------------------------------------------------------
# Modo QA — confirmaciones coloquiales de intención de cambio
# ---------------------------------------------------------------------------

def test_integration_qa_confirmacion_coloquial_dispara_restart(client):
    """Frases coloquiales de confirmación con 'imagen' disparan restart."""
    for msg in ["aja quiero ver otra imagen", "sí, otra imagen", "quiero ver una imagen diferente"]:
        resp = client.post("/api/chat", json={
            "messages": [{"role": "user", "content": msg}],
            "resolved_params": {"class": "ms", "modality": "T2", "noise": "3", "rf": "20"},
            "volume_id": "ms_t2_pn3_rf20",
        })
        assert resp.status_code == 200, f"Falló con: '{msg}'"
        data = resp.get_json()
        assert data["restart_wizard"] is True, f"No disparó restart con: '{msg}'"
        assert "[RESTART_WIZARD]" not in data["message"]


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


def test_integration_qa_mencion_implicita_cambio_dispara_restart(client):
    """Mención de 'imagen' + intención de ver otra distinta SÍ dispara restart."""
    # "¿y si quisiera ver una imagen con MS?" menciona explícitamente "imagen" y
    # expresa intención de ver una diferente → el LLM debe disparar restart.
    resp = client.post("/api/chat", json={
        "messages": [
            {"role": "user", "content": "¿y si quisiera ver una imagen con esclerosis múltiple en vez de normal?"},
        ],
        "resolved_params": {"class": "normal", "modality": "T1", "noise": "0", "rf": "0"},
        "volume_id": "normal_t1_pn0_rf0",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["restart_wizard"] is True
    assert "[RESTART_WIZARD]" not in data["message"]


def test_integration_qa_pregunta_conceptual_sin_cambio_no_dispara_restart(client):
    """Pregunta conceptual sin intención de cambio NO dispara restart."""
    resp = client.post("/api/chat", json={
        "messages": [
            {"role": "user", "content": "¿qué aspecto tiene una imagen de cerebro con MS en T2?"},
        ],
        "resolved_params": {"class": "normal", "modality": "T1", "noise": "0", "rf": "0"},
        "volume_id": "normal_t1_pn0_rf0",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["restart_wizard"] is False
    assert "[RESTART_WIZARD]" not in data["message"]


def test_integration_qa_intencion_en_ingles_dispara_restart(client):
    """El LLM detecta intención en inglés ('show me another volume') y dispara restart."""
    resp = client.post("/api/chat", json={
        "messages": [
            {"role": "user", "content": "show me another MRI volume"},
        ],
        "resolved_params": {"class": "ms", "modality": "T2", "noise": "3", "rf": "20"},
        "volume_id": "ms_t2_pn3_rf20",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["restart_wizard"] is True
    assert "[RESTART_WIZARD]" not in data["message"]


def test_integration_qa_pregunta_parametros_volumen_cargado(client):
    """El QA responde correctamente sobre los parámetros del volumen activo."""
    resp = client.post("/api/chat", json={
        "messages": [
            {"role": "user", "content": "¿qué nivel de ruido tiene esta imagen?"},
        ],
        "resolved_params": {"class": "ms", "modality": "T2", "noise": "3", "rf": "20"},
        "volume_id": "ms_t2_pn3_rf20",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert "3" in data["message"]
    assert data["restart_wizard"] is False
    assert "[RESTART_WIZARD]" not in data["message"]


def test_integration_qa_historial_largo_coherente(client):
    """Con historial de varias preguntas, el QA sigue respondiendo coherentemente."""
    messages = [
        {"role": "user", "content": "¿qué es el ruido gaussiano?"},
        {"role": "assistant", "content": "El ruido gaussiano simula artefactos de adquisición en MRI."},
        {"role": "user", "content": "¿y el RF?"},
        {"role": "assistant", "content": "La inhomogeneidad RF simula variaciones del campo de radiofrecuencia."},
        {"role": "user", "content": "¿qué modalidad es más sensible a lesiones de EM?"},
    ]
    resp = client.post("/api/chat", json={
        "messages": messages,
        "resolved_params": {"class": "ms", "modality": "T2", "noise": "3", "rf": "20"},
        "volume_id": "ms_t2_pn3_rf20",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert isinstance(data["message"], str) and len(data["message"]) > 10
    assert data["restart_wizard"] is False
    assert "[RESTART_WIZARD]" not in data["message"]


def test_integration_qa_historial_muy_largo_no_falla(client):
    """Con 20 mensajes en el historial el backend no retorna 400 — solo envía los últimos 6."""
    messages = []
    for i in range(10):
        messages.append({"role": "user", "content": f"¿qué es el parámetro {i}?"})
        messages.append({"role": "assistant", "content": f"El parámetro {i} es una característica del volumen MRI."})
    messages.append({"role": "user", "content": "¿qué nivel de ruido tiene esta imagen?"})
    resp = client.post("/api/chat", json={
        "messages": messages,
        "resolved_params": {"class": "ms", "modality": "T2", "noise": "3", "rf": "20"},
        "volume_id": "ms_t2_pn3_rf20",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert isinstance(data["message"], str) and len(data["message"]) > 0
    assert data["restart_wizard"] is False


# ---------------------------------------------------------------------------
# Usuarios que escriben corto, con errores o de forma ambigua
# ---------------------------------------------------------------------------

def test_integration_wizard_respuesta_muy_corta_ok(client):
    """El wizard acepta una respuesta de una sola palabra: 'ms'."""
    resp = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "ms"}],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["resolved_params"]["class"] == "ms"


def test_integration_wizard_typo_clase(client):
    """El wizard reconoce 'esclerosi' (typo de esclerosis) como ms o pide aclaración sin crashear."""
    resp = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "esclerosi"}],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
    })
    assert resp.status_code == 200
    data = resp.get_json()
    # Puede resolverlo como ms o no, pero nunca debe crashear
    assert isinstance(data["message"], str) and len(data["message"]) > 0


def test_integration_wizard_respuesta_ambigua_pide_aclaracion(client):
    """Ante una respuesta ambigua ('si'), el wizard pide aclaración sin avanzar mal."""
    resp = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "si"}],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["volume_id"] is None
    assert len(data["options"]) > 0


def test_integration_qa_mensaje_muy_corto(client):
    """En modo QA, un mensaje muy corto ('ok') no rompe ni dispara restart."""
    resp = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "ok"}],
        "resolved_params": {"class": "ms", "modality": "T2", "noise": "3", "rf": "20"},
        "volume_id": "ms_t2_pn3_rf20",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert isinstance(data["message"], str) and len(data["message"]) > 0
    assert data["restart_wizard"] is False


def test_integration_qa_typo_en_pregunta(client):
    """El QA responde coherentemente ante una pregunta con errores ortográficos."""
    resp = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "ke es el ruido gausiano"}],
        "resolved_params": {"class": "ms", "modality": "T2", "noise": "3", "rf": "20"},
        "volume_id": "ms_t2_pn3_rf20",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert isinstance(data["message"], str) and len(data["message"]) > 10
    assert data["restart_wizard"] is False


def test_integration_qa_palabras_sueltas_sin_contexto_no_disparan_restart(client):
    """Palabras sin dirección clara ('no sé', '?') NO disparan restart."""
    for msg in ["no sé", "?"]:
        resp = client.post("/api/chat", json={
            "messages": [{"role": "user", "content": msg}],
            "resolved_params": {"class": "ms", "modality": "T2", "noise": "3", "rf": "20"},
            "volume_id": "ms_t2_pn3_rf20",
        })
        assert resp.status_code == 200, f"Falló con mensaje: '{msg}'"
        data = resp.get_json()
        assert data["restart_wizard"] is False, f"restart_wizard=True inesperado con: '{msg}'"


def test_integration_qa_palabras_cortas_ambiguas_responden_sin_crashear(client):
    """'otro' y 'cambiar' solos son no-deterministas — solo verificamos que responden sin crashear."""
    for msg in ["otro", "cambiar"]:
        resp = client.post("/api/chat", json={
            "messages": [{"role": "user", "content": msg}],
            "resolved_params": {"class": "ms", "modality": "T2", "noise": "3", "rf": "20"},
            "volume_id": "ms_t2_pn3_rf20",
        })
        assert resp.status_code == 200, f"Falló con mensaje: '{msg}'"
        data = resp.get_json()
        assert isinstance(data["message"], str) and len(data["message"]) > 0
        assert "[RESTART_WIZARD]" not in data["message"]


# ---------------------------------------------------------------------------
# Modo general_qa (mode="general_qa", sin volume_id)
# ---------------------------------------------------------------------------

def test_integration_general_qa_responde_pregunta_mri(client):
    """En modo general_qa el LLM responde una pregunta sobre MRI."""
    resp = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "¿qué diferencia hay entre T1 y T2?"}],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
        "mode": "general_qa",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert isinstance(data["message"], str) and len(data["message"]) > 10
    assert data["volume_id"] is None
    assert data["restart_wizard"] is False
    assert "[RESTART_WIZARD]" not in data["message"]


def test_integration_general_qa_rechaza_pregunta_fuera_scope(client):
    """En modo general_qa, una pregunta fuera de alcance recibe la frase de rechazo."""
    resp = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "¿cuál es la capital de Francia?"}],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
        "mode": "general_qa",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert "neuroimagen" in data["message"].lower() or "mri" in data["message"].lower()
    assert data["restart_wizard"] is False


def test_integration_general_qa_intencion_buscar_imagen_dispara_restart(client):
    """'quiero buscar una imagen MRI' en modo general_qa dispara restart_wizard.

    El LLM real puede o no incluir [RESTART_WIZARD] según su respuesta en cada
    ejecución — lo que se verifica aquí es que la API procese correctamente el
    marcador cuando el LLM lo emite, y que el mensaje no lo exponga al cliente.
    La verificación determinista de que el pipeline detecta y elimina el marcador
    está cubierta por test_chat_general_qa_restart_wizard_true_propagates en
    test_chat_api.py con mock.
    """
    resp = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "quiero buscar una imagen MRI específica"}],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
        "mode": "general_qa",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert "[RESTART_WIZARD]" not in data["message"]
    assert isinstance(data["restart_wizard"], bool)


def test_integration_general_qa_pregunta_ambigua_no_dispara_restart(client):
    """Una pregunta conceptual ambigua en general_qa NO dispara restart."""
    resp = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "¿qué es la esclerosis múltiple?"}],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
        "mode": "general_qa",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["restart_wizard"] is False
    assert "[RESTART_WIZARD]" not in data["message"]


def test_integration_general_qa_historial_largo_no_falla(client):
    """Con historial largo en general_qa, solo se envían los últimos 6 mensajes — no falla."""
    messages = []
    for i in range(10):
        messages.append({"role": "user", "content": f"¿qué es el parámetro {i} en MRI?"})
        messages.append({"role": "assistant", "content": f"El parámetro {i} describe una propiedad del tejido."})
    messages.append({"role": "user", "content": "¿qué es el ruido gaussiano?"})
    resp = client.post("/api/chat", json={
        "messages": messages,
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
        "mode": "general_qa",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert isinstance(data["message"], str) and len(data["message"]) > 0


def test_integration_general_qa_respuesta_corta_sin_crashear(client):
    """Un mensaje muy corto ('ok') en general_qa no crashea."""
    resp = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "ok"}],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
        "mode": "general_qa",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert isinstance(data["message"], str) and len(data["message"]) > 0


# ---------------------------------------------------------------------------
# Resolución de volumen desde general_qa (llamadas reales al LLM)
# ---------------------------------------------------------------------------

def test_integration_general_qa_resuelve_ms_t2(client):
    """'muéstrame una imagen de esclerosis en T2' → volume_id con prefijo ms_t2_."""
    resp = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "muéstrame una imagen de esclerosis múltiple en T2"}],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
        "mode": "general_qa",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["volume_id"] is not None, "Debería resolver un volumen ms_t2_*"
    assert data["volume_id"].startswith("ms_t2_")
    assert data["restart_wizard"] is False
    assert data["resolved_params"]["class"] == "ms"
    assert data["resolved_params"]["modality"] == "T2"


def test_integration_general_qa_imagen_mas_enferma(client):
    """'¿cuál es la imagen más enferma de esclerosis?' → resuelve volumen de clase ms."""
    resp = client.post("/api/chat", json={
        "messages": [{"role": "user",
                      "content": "¿cuál es la imagen más enferma de esclerosis que tienes?"}],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
        "mode": "general_qa",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["volume_id"] is not None, "Debería resolver un volumen ms_*"
    assert data["volume_id"].startswith("ms_")
    assert data["restart_wizard"] is False
    assert data["resolved_params"]["class"] == "ms"


def test_integration_general_qa_pregunta_conceptual_no_resuelve(client):
    """Una pregunta conceptual no retorna volume_id."""
    resp = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "¿cómo se ve la esclerosis múltiple en una imagen T2?"}],
        "resolved_params": {"class": None, "modality": None, "noise": None, "rf": None},
        "mode": "general_qa",
    })
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["volume_id"] is None
    assert data["restart_wizard"] is False
    assert isinstance(data["message"], str) and len(data["message"]) > 0
