# Chat Assistant MRI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a collapsible FAB chat assistant to the MRI dashboard that uses Mistral-7B-Instruct via HuggingFace Inference API to guide users through natural-language volume selection, while leaving all existing manual filters intact.

**Architecture:** The chat is a separate layer on top of the existing dashboard — it sends conversation history + resolved params to `POST /api/chat`, receives a structured JSON response from a new Flask service that calls HuggingFace, and on completion updates the exact same React state that the manual filters use (`activeClass`, `modality`, `noise`, `rf`, `selectedId`).

**Tech Stack:** React 19 (hooks, no context), Flask 3.0 blueprint, `requests` + `python-dotenv`, HuggingFace Inference API (`mistralai/Mistral-7B-Instruct-v0.3`)

---

## File Map

| File | Action | Responsibility |
|------|--------|----------------|
| `DataBase/api/routes/chat.py` | Create | `POST /api/chat` endpoint — validates request, calls service, returns response |
| `DataBase/api/services/chat_service.py` | Create | Build Mistral prompt, call HF API, parse + validate JSON response, approximate params |
| `DataBase/api/app.py` | Modify | Register `chat_bp` blueprint |
| `DataBase/api/requirements.txt` | Modify | Add `requests>=2.31`, `python-dotenv>=1.0` |
| `.env.example` | Create | Template for `HF_API_KEY` |
| `.gitignore` | Modify | Add `.env` entry |
| `DataBase/api/tests/test_chat_api.py` | Create | Integration tests for `/api/chat` |
| `frontend/src/useChatStore.js` | Create | Hook managing chat state, API calls, syncing resolved volume to parent setters |
| `frontend/src/ChatPanel.jsx` | Create | Popover UI — message bubbles, option buttons, text input, spinner |
| `frontend/src/ChatFab.jsx` | Create | Fixed circular FAB button that toggles ChatPanel |
| `frontend/src/MainViewer.jsx` | Modify | Mount `<ChatFab>`, pass state setters to `useChatStore` |

---

## Task 1: Backend dependencies and env setup

**Files:**
- Modify: `DataBase/api/requirements.txt`
- Create: `.env.example`
- Modify: `.gitignore`

- [ ] **Step 1: Update requirements.txt**

Replace the contents of `DataBase/api/requirements.txt` with:

```
flask>=3.0
nibabel>=5.0
numpy>=1.24
Pillow>=10.0
requests>=2.31
python-dotenv>=1.0
```

- [ ] **Step 2: Create .env.example**

Create `DataBase/api/.env.example`:

```
# HuggingFace Inference API key
# Get yours at https://huggingface.co/settings/tokens
HF_API_KEY=hf_your_token_here
```

- [ ] **Step 3: Add .env to .gitignore**

The current `.gitignore` at the project root doesn't include `.env`. Add it:

```
__pycache__/
*.pyc
*.mnc.gz
*.nii.gz
DataBase/data/
.venv/
.env
DataBase/api/.env
```

- [ ] **Step 4: Install new deps in the local venv**

```bash
cd "DataBase/api"
pip install requests>=2.31 python-dotenv>=1.0
```

Expected: packages install without errors.

- [ ] **Step 5: Commit**

```bash
git add DataBase/api/requirements.txt DataBase/api/.env.example .gitignore
git commit -m "chore: add requests, python-dotenv deps and .env template"
```

---

## Task 2: chat_service.py — HuggingFace call + param validation

**Files:**
- Create: `DataBase/api/services/chat_service.py`
- Create: `DataBase/api/tests/test_chat_service.py`

### Valid parameter space (memorize this):

```python
VALID_CLASSES    = {"normal", "ms"}
VALID_MODALITIES = {"T1", "T2", "PD"}
VALID_NOISES     = {"0", "1", "3", "5", "7", "9"}
VALID_RFS        = {"0", "20", "40"}
```

- [ ] **Step 1: Write failing tests for param approximation**

Create `DataBase/api/tests/test_chat_service.py`:

```python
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

def test_build_volume_id():
    params = {"class": "normal", "modality": "T2", "noise": "3", "rf": "20"}
    assert build_volume_id(params) == "normal_t2_pn3_rf20"

def test_build_volume_id_ms():
    params = {"class": "ms", "modality": "PD", "noise": "9", "rf": "40"}
    assert build_volume_id(params) == "ms_pd_pn9_rf40"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd "DataBase/api"
python -m pytest tests/test_chat_service.py -v 2>&1 | head -30
```

Expected: `ModuleNotFoundError` or `ImportError` — service doesn't exist yet.

- [ ] **Step 3: Create chat_service.py**

Create `DataBase/api/services/chat_service.py`:

```python
import os
import json
import re
import requests
from dotenv import load_dotenv

load_dotenv()

HF_API_KEY = os.environ.get("HF_API_KEY", "")
HF_MODEL_URL = "https://api-inference.huggingface.co/models/mistralai/Mistral-7B-Instruct-v0.3"
HF_TIMEOUT = 30  # seconds

VALID_PARAMS = {
    "class":    ["normal", "ms"],
    "modality": ["T1", "T2", "PD"],
    "noise":    ["0", "1", "3", "5", "7", "9"],
    "rf":       ["0", "20", "40"],
}

SYSTEM_PROMPT = """Eres un asistente especializado en imágenes MRI del cerebro. Tu tarea es ayudar \
al usuario a seleccionar un volumen MRI de una base de datos con exactamente 108 volúmenes.

Los parámetros válidos son:
- class: "normal" (cerebro sano) o "ms" (Esclerosis Múltiple)
- modality: "T1", "T2", "PD" (Densidad de Protones)
- noise: 0, 1, 3, 5, 7, 9 (porcentaje de ruido agregado)
- rf: 0, 20, 40 (porcentaje de inhomogeneidad de campo RF)

Estado actual de parámetros resueltos: {resolved_params}

Instrucciones OBLIGATORIAS:
1. Haz UNA SOLA pregunta a la vez sobre el siguiente parámetro que sea null.
2. Cuando el usuario dé texto libre, interpreta y extrae el parámetro más probable.
3. Si el valor pedido está fuera del rango válido, usa el valor válido más cercano e infórmalo.
4. Cuando TODOS los parámetros estén resueltos (ninguno es null), calcula el volume_id y termina.
5. Responde ÚNICAMENTE con JSON válido, sin texto adicional, con este schema exacto:
{{
  "message": "texto para mostrar al usuario",
  "options": ["opción1", "opción2"],
  "resolved_params": {{"class": ..., "modality": ..., "noise": ..., "rf": ...}},
  "volume_id": null,
  "approximated": false,
  "approximation_note": null
}}
El campo volume_id sigue el patrón: {{class}}_{{modality_lowercase}}_pn{{noise}}_rf{{rf}}
Ejemplo: "normal_t2_pn3_rf20"
"""


def approximate_params(params: dict) -> tuple[dict, bool, str | None]:
    """
    Recibe un dict con class/modality/noise/rf (todos como strings o None).
    Para cada parámetro no-None que esté fuera del rango válido, lo aproxima
    al valor más cercano. Retorna (params_corregidos, fue_aproximado, nota).
    """
    result = dict(params)
    approximated = False
    notes = []

    # Aproximar noise (numérico)
    if result.get("noise") is not None:
        valid_noises = [int(n) for n in VALID_PARAMS["noise"]]
        try:
            requested = float(result["noise"])
            closest = min(valid_noises, key=lambda x: abs(x - requested))
            closest_str = str(closest)
            if closest_str != result["noise"]:
                notes.append(f"Ruido {result['noise']}% no disponible, se usó {closest_str}%.")
                result["noise"] = closest_str
                approximated = True
        except (ValueError, TypeError):
            result["noise"] = "0"
            approximated = True
            notes.append(f"Ruido '{result['noise']}' no reconocido, se usó 0%.")

    # Aproximar rf (numérico)
    if result.get("rf") is not None:
        valid_rfs = [int(r) for r in VALID_PARAMS["rf"]]
        try:
            requested = float(result["rf"])
            closest = min(valid_rfs, key=lambda x: abs(x - requested))
            closest_str = str(closest)
            if closest_str != result["rf"]:
                notes.append(f"RF {result['rf']}% no disponible, se usó {closest_str}%.")
                result["rf"] = closest_str
                approximated = True
        except (ValueError, TypeError):
            result["rf"] = "0"
            approximated = True
            notes.append(f"RF '{result['rf']}' no reconocido, se usó 0%.")

    # Validar class y modality (categóricos — no aproximar, solo normalizar)
    if result.get("class") and result["class"] not in VALID_PARAMS["class"]:
        result["class"] = None
    if result.get("modality") and result["modality"] not in VALID_PARAMS["modality"]:
        result["modality"] = None

    note = " ".join(notes) if notes else None
    return result, approximated, note


def build_volume_id(params: dict) -> str:
    """Construye el volume_id desde params completos."""
    return (
        f"{params['class']}_{params['modality'].lower()}"
        f"_pn{params['noise']}_rf{params['rf']}"
    )


def _extract_json(text: str) -> dict:
    """Extrae el primer bloque JSON válido del texto del LLM."""
    # Buscar entre llaves
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if match:
        return json.loads(match.group())
    raise ValueError(f"No JSON found in LLM response: {text[:200]}")


def call_llm(messages: list[dict], resolved_params: dict) -> dict:
    """
    Llama a Mistral-7B-Instruct en HuggingFace Inference API.
    Retorna el dict estructurado {message, options, resolved_params, volume_id,
    approximated, approximation_note}.
    Lanza RuntimeError si la API no está disponible o retorna JSON inválido tras 1 reintento.
    """
    if not HF_API_KEY:
        raise RuntimeError("HF_API_KEY no configurada.")

    system = SYSTEM_PROMPT.format(resolved_params=json.dumps(resolved_params, ensure_ascii=False))

    # Formato de mensajes para Mistral Instruct
    prompt_parts = [f"<s>[INST] {system} [/INST]"]
    for msg in messages:
        if msg["role"] == "user":
            prompt_parts.append(f"[INST] {msg['content']} [/INST]")
        else:
            prompt_parts.append(msg["content"])
    # Si el último mensaje es del usuario, Mistral responde a continuación
    if not messages or messages[-1]["role"] == "assistant":
        prompt_parts.append("[INST] Continúa el wizard. [/INST]")

    full_prompt = "\n".join(prompt_parts)

    headers = {"Authorization": f"Bearer {HF_API_KEY}"}
    payload = {
        "inputs": full_prompt,
        "parameters": {
            "max_new_tokens": 400,
            "temperature": 0.2,
            "return_full_text": False,
        },
    }

    for attempt in range(2):
        try:
            resp = requests.post(HF_MODEL_URL, headers=headers, json=payload, timeout=HF_TIMEOUT)
            resp.raise_for_status()
            raw_text = resp.json()[0]["generated_text"]
            parsed = _extract_json(raw_text)
            break
        except (requests.RequestException, KeyError, IndexError, json.JSONDecodeError, ValueError) as e:
            if attempt == 1:
                raise RuntimeError(f"LLM call failed after 2 attempts: {e}") from e

    # Aproximar parámetros recibidos del LLM antes de retornar
    llm_params = parsed.get("resolved_params", resolved_params)
    llm_params, was_approximated, approx_note = approximate_params(llm_params)
    parsed["resolved_params"] = llm_params

    if was_approximated:
        parsed["approximated"] = True
        parsed["approximation_note"] = approx_note

    # Si todos los params están completos, construir volume_id
    all_params = ["class", "modality", "noise", "rf"]
    if all(llm_params.get(p) for p in all_params):
        parsed["volume_id"] = build_volume_id(llm_params)
        parsed["options"] = []

    return parsed
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd "DataBase/api"
python -m pytest tests/test_chat_service.py -v
```

Expected:
```
tests/test_chat_service.py::test_approximate_params_all_valid PASSED
tests/test_chat_service.py::test_approximate_noise_out_of_range_high PASSED
tests/test_chat_service.py::test_approximate_noise_out_of_range_low PASSED
tests/test_chat_service.py::test_approximate_rf_out_of_range PASSED
tests/test_chat_service.py::test_build_volume_id PASSED
tests/test_chat_service.py::test_build_volume_id_ms PASSED
6 passed
```

- [ ] **Step 5: Commit**

```bash
git add DataBase/api/services/chat_service.py DataBase/api/tests/test_chat_service.py
git commit -m "feat(backend): add chat_service with HF Mistral call and param approximation"
```

---

## Task 3: POST /api/chat route

**Files:**
- Create: `DataBase/api/routes/chat.py`
- Modify: `DataBase/api/app.py`
- Create tests in: `DataBase/api/tests/test_chat_api.py`

- [ ] **Step 1: Write failing tests for the endpoint**

Create `DataBase/api/tests/test_chat_api.py`:

```python
import pytest
import json
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app import app

@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c

def test_chat_missing_hf_key_returns_503(client, monkeypatch):
    monkeypatch.setattr("services.chat_service.HF_API_KEY", "")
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

def test_chat_invalid_body_returns_400(client):
    resp = client.post("/api/chat", json={})
    assert resp.status_code == 400

def test_chat_calls_llm_and_returns_structured_response(client, monkeypatch):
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd "DataBase/api"
python -m pytest tests/test_chat_api.py -v 2>&1 | head -20
```

Expected: `ImportError` — `routes/chat.py` doesn't exist yet.

- [ ] **Step 3: Create routes/chat.py**

Create `DataBase/api/routes/chat.py`:

```python
from flask import Blueprint, jsonify, request
from services.chat_service import call_llm, HF_API_KEY

chat_bp = Blueprint("chat", __name__)

REQUIRED_PARAM_KEYS = {"class", "modality", "noise", "rf"}


@chat_bp.route("/chat", methods=["POST"])
def chat():
    """
    Recibe el historial de mensajes y los parámetros resueltos hasta el momento.
    Llama al LLM de Mistral y retorna la siguiente pregunta o el volume_id final.

    Request body:
      {
        "messages": [{"role": "user"|"assistant", "content": "..."}],
        "resolved_params": {"class": null, "modality": null, "noise": null, "rf": null}
      }
    """
    if not HF_API_KEY:
        return jsonify({
            "error": "HF_API_KEY no configurada en el servidor.",
            "message": "El asistente no está disponible en este momento.",
        }), 503

    body = request.get_json(silent=True)
    if not body or "resolved_params" not in body:
        return jsonify({"error": "Body inválido. Se requiere 'resolved_params'."}), 400

    resolved_params = body.get("resolved_params", {})
    if not isinstance(resolved_params, dict) or not REQUIRED_PARAM_KEYS.issubset(resolved_params.keys()):
        return jsonify({
            "error": "resolved_params debe contener: class, modality, noise, rf."
        }), 400

    messages = body.get("messages", [])
    if not isinstance(messages, list):
        return jsonify({"error": "'messages' debe ser una lista."}), 400

    try:
        result = call_llm(messages, resolved_params)
        return jsonify(result), 200
    except RuntimeError as e:
        return jsonify({
            "error": str(e),
            "message": "No pude conectar con el asistente. Intenta de nuevo.",
        }), 503
```

- [ ] **Step 4: Register chat_bp in app.py**

Modify `DataBase/api/app.py` — add the import and `register_blueprint` call after the volumes blueprint:

```python
import os
from pathlib import Path
from flask import Flask, send_from_directory
from routes.volumes import volumes_bp
from routes.chat import chat_bp          # ← ADD THIS LINE

STATIC_DIR = Path(__file__).resolve().parent.parent.parent / "static"

app = Flask(__name__, static_folder=str(STATIC_DIR) if STATIC_DIR.exists() else None)
app.register_blueprint(volumes_bp, url_prefix="/api")
app.register_blueprint(chat_bp,    url_prefix="/api")    # ← ADD THIS LINE

# Camila va a añadir sus blueprints aquí:
# ...

if STATIC_DIR.exists():
    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def serve_frontend(path):
        file_path = STATIC_DIR / path
        if path and file_path.exists() and file_path.is_file():
            return send_from_directory(STATIC_DIR, path)
        return send_from_directory(STATIC_DIR, "index.html")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=True, port=port)
```

- [ ] **Step 5: Run all backend tests**

```bash
cd "DataBase/api"
python -m pytest tests/ -v
```

Expected: all tests pass, including the existing 11 tests in `test_volumes_api.py` plus the new ones.

- [ ] **Step 6: Smoke test the endpoint manually**

```bash
cd "DataBase/api"
python -m flask run &
sleep 2
curl -s -X POST http://localhost:5000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"messages":[],"resolved_params":{"class":null,"modality":null,"noise":null,"rf":null}}' \
  | python -m json.tool
```

Expected: JSON with `message`, `options`, `resolved_params`, `volume_id: null`. If `HF_API_KEY` is not set, expect `503` with a clear error message.

- [ ] **Step 7: Commit**

```bash
git add DataBase/api/routes/chat.py DataBase/api/app.py DataBase/api/tests/test_chat_api.py
git commit -m "feat(backend): add POST /api/chat endpoint with Mistral-7B integration"
```

---

## Task 4: useChatStore.js hook

**Files:**
- Create: `frontend/src/useChatStore.js`

This hook manages all chat state and talks to the backend. It receives the four state setters from `MainViewer` so it can sync the resolved volume.

- [ ] **Step 1: Create useChatStore.js**

Create `frontend/src/useChatStore.js`:

```js
import { useState, useCallback } from "react";

const API = "/api";

const EMPTY_PARAMS = { class: null, modality: null, noise: null, rf: null };

export function useChatStore({ setActiveClass, setModality, setNoise, setRf, setSelectedId }) {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([]);
  const [resolvedParams, setResolvedParams] = useState(EMPTY_PARAMS);
  const [currentOptions, setCurrentOptions] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [hasPendingQuestion, setHasPendingQuestion] = useState(false);

  const _applyResponse = useCallback((data) => {
    // Append assistant message to history
    setMessages((prev) => [
      ...prev,
      { role: "assistant", content: data.message },
    ]);
    setCurrentOptions(data.options || []);
    setResolvedParams(data.resolved_params || EMPTY_PARAMS);

    if (data.volume_id) {
      const p = data.resolved_params;
      // Sync manual filters — user sees the filters update
      setActiveClass(p.class);
      setModality(p.modality);
      setNoise(p.noise);
      setRf(p.rf);
      setSelectedId(data.volume_id);
      setHasPendingQuestion(false);
    } else {
      setHasPendingQuestion(true);
    }
  }, [setActiveClass, setModality, setNoise, setRf, setSelectedId]);

  const _callBackend = useCallback(async (newMessages, currentParams) => {
    setIsLoading(true);
    try {
      const resp = await fetch(`${API}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: newMessages, resolved_params: currentParams }),
      });
      const data = await resp.json();
      if (!resp.ok) {
        setMessages((prev) => [
          ...prev,
          { role: "assistant", content: data.message || "Error al conectar con el asistente." },
        ]);
        setCurrentOptions([]);
      } else {
        _applyResponse(data);
      }
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: "No pude conectar con el asistente. Intenta de nuevo." },
      ]);
      setCurrentOptions([]);
    } finally {
      setIsLoading(false);
    }
  }, [_applyResponse]);

  const open = useCallback(() => {
    setIsOpen(true);
    // First open: trigger wizard start
    if (messages.length === 0) {
      _callBackend([], EMPTY_PARAMS);
    }
  }, [messages.length, _callBackend]);

  const close = useCallback(() => {
    setIsOpen(false);
    setHasPendingQuestion(false);
  }, []);

  const sendMessage = useCallback((text) => {
    if (!text.trim() || isLoading) return;
    const userMsg = { role: "user", content: text.trim() };
    const newMessages = [...messages, userMsg];
    setMessages(newMessages);
    setCurrentOptions([]);
    _callBackend(newMessages, resolvedParams);
  }, [messages, resolvedParams, isLoading, _callBackend]);

  const selectOption = useCallback((option) => {
    if (isLoading) return;
    sendMessage(option);
  }, [isLoading, sendMessage]);

  const reset = useCallback(() => {
    setMessages([]);
    setResolvedParams(EMPTY_PARAMS);
    setCurrentOptions([]);
    setHasPendingQuestion(false);
    // Trigger wizard start again
    _callBackend([], EMPTY_PARAMS);
  }, [_callBackend]);

  return {
    isOpen, hasPendingQuestion,
    messages, currentOptions, isLoading, resolvedParams,
    open, close, sendMessage, selectOption, reset,
  };
}
```

- [ ] **Step 2: Verify no syntax errors**

```bash
cd "frontend"
node --input-type=module < src/useChatStore.js 2>&1 || echo "syntax check done"
```

Expected: no output or `syntax check done` (import errors are OK — just checking syntax).

- [ ] **Step 3: Commit**

```bash
git add frontend/src/useChatStore.js
git commit -m "feat(frontend): add useChatStore hook for chat state and HF API calls"
```

---

## Task 5: ChatPanel.jsx component

**Files:**
- Create: `frontend/src/ChatPanel.jsx`

- [ ] **Step 1: Create ChatPanel.jsx**

Create `frontend/src/ChatPanel.jsx`:

```jsx
export default function ChatPanel({ isOpen, messages, currentOptions, isLoading, onSendMessage, onSelectOption, onReset, onClose }) {
  if (!isOpen) return null;

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      const text = e.target.value.trim();
      if (text) {
        onSendMessage(text);
        e.target.value = "";
      }
    }
  };

  const handleSendClick = (e) => {
    const input = e.currentTarget.previousSibling;
    const text = input.value.trim();
    if (text) {
      onSendMessage(text);
      input.value = "";
    }
  };

  return (
    <div style={{
      position: "fixed", bottom: 84, right: 24, zIndex: 1001,
      width: 340, maxWidth: "calc(100vw - 48px)",
      height: 480, maxHeight: "calc(100vh - 120px)",
      background: "#161b22", border: "1px solid #30363d",
      borderRadius: 16, boxShadow: "0 8px 32px rgba(0,0,0,0.6)",
      display: "flex", flexDirection: "column", overflow: "hidden",
    }}>

      {/* Header */}
      <div style={{
        padding: "12px 16px", borderBottom: "1px solid #21262d",
        display: "flex", alignItems: "center", justifyContent: "space-between",
        background: "#0d1117", flexShrink: 0,
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <span style={{ fontSize: 18 }}>🤖</span>
          <span style={{ fontSize: 13, fontWeight: 700, color: "#e6edf3" }}>Asistente MRI</span>
        </div>
        <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <button
            onClick={onReset}
            title="Nueva conversación"
            style={{
              background: "none", border: "none", color: "#8b949e",
              cursor: "pointer", fontSize: 14, padding: "2px 6px",
              borderRadius: 4, lineHeight: 1,
            }}
          >↺</button>
          <button
            onClick={onClose}
            style={{
              background: "none", border: "none", color: "#8b949e",
              cursor: "pointer", fontSize: 18, padding: "0 4px",
              lineHeight: 1,
            }}
          >×</button>
        </div>
      </div>

      {/* Messages */}
      <div style={{
        flex: 1, overflowY: "auto", padding: "12px 14px",
        display: "flex", flexDirection: "column", gap: 10,
      }}>
        {messages.map((msg, i) => (
          <div key={i} style={{
            display: "flex",
            justifyContent: msg.role === "user" ? "flex-end" : "flex-start",
          }}>
            <div style={{
              maxWidth: "82%",
              background: msg.role === "user" ? "#1f6feb" : "#21262d",
              color: "#e6edf3",
              borderRadius: msg.role === "user" ? "14px 14px 4px 14px" : "14px 14px 14px 4px",
              padding: "8px 12px",
              fontSize: 13,
              lineHeight: 1.5,
            }}>
              {msg.content}
            </div>
          </div>
        ))}

        {/* Loading indicator */}
        {isLoading && (
          <div style={{ display: "flex", justifyContent: "flex-start" }}>
            <div style={{
              background: "#21262d", borderRadius: "14px 14px 14px 4px",
              padding: "10px 14px", display: "flex", gap: 5, alignItems: "center",
            }}>
              {[0, 1, 2].map((i) => (
                <span key={i} style={{
                  width: 7, height: 7, borderRadius: "50%",
                  background: "#4fc3f7",
                  animation: `pulse 1.2s ease-in-out ${i * 0.2}s infinite`,
                  display: "inline-block",
                }} />
              ))}
            </div>
          </div>
        )}

        {/* Option buttons */}
        {!isLoading && currentOptions.length > 0 && (
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginTop: 4 }}>
            {currentOptions.map((opt, i) => (
              <button
                key={i}
                onClick={() => onSelectOption(opt)}
                style={{
                  background: "#1a3a4a", border: "1px solid #4fc3f7",
                  color: "#4fc3f7", borderRadius: 20,
                  padding: "5px 14px", fontSize: 12,
                  cursor: "pointer", transition: "all .15s",
                }}
                onMouseEnter={(e) => { e.target.style.background = "#1f6feb"; e.target.style.borderColor = "#1f6feb"; e.target.style.color = "#fff"; }}
                onMouseLeave={(e) => { e.target.style.background = "#1a3a4a"; e.target.style.borderColor = "#4fc3f7"; e.target.style.color = "#4fc3f7"; }}
              >
                {opt}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Input */}
      <div style={{
        padding: "10px 12px", borderTop: "1px solid #21262d",
        display: "flex", gap: 8, alignItems: "center",
        background: "#0d1117", flexShrink: 0,
      }}>
        <input
          type="text"
          placeholder="Describe qué quieres ver..."
          disabled={isLoading}
          onKeyDown={handleKeyDown}
          style={{
            flex: 1, background: "#161b22", border: "1px solid #30363d",
            color: "#e6edf3", borderRadius: 20,
            padding: "7px 14px", fontSize: 13, outline: "none",
          }}
        />
        <button
          onClick={handleSendClick}
          disabled={isLoading}
          style={{
            background: "#1f6feb", border: "none", color: "#fff",
            borderRadius: "50%", width: 34, height: 34,
            cursor: isLoading ? "not-allowed" : "pointer",
            fontSize: 16, display: "flex", alignItems: "center", justifyContent: "center",
            opacity: isLoading ? 0.5 : 1,
          }}
        >→</button>
      </div>

      <style>{`
        @keyframes pulse {
          0%, 80%, 100% { transform: scale(0.7); opacity: 0.5; }
          40% { transform: scale(1); opacity: 1; }
        }
      `}</style>
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/ChatPanel.jsx
git commit -m "feat(frontend): add ChatPanel popover component"
```

---

## Task 6: ChatFab.jsx component

**Files:**
- Create: `frontend/src/ChatFab.jsx`

- [ ] **Step 1: Create ChatFab.jsx**

Create `frontend/src/ChatFab.jsx`:

```jsx
export default function ChatFab({ isOpen, hasPendingQuestion, onClick }) {
  return (
    <button
      onClick={onClick}
      title={isOpen ? "Cerrar asistente" : "Abrir asistente MRI"}
      style={{
        position: "fixed", bottom: 24, right: 24, zIndex: 1002,
        width: 52, height: 52, borderRadius: "50%",
        background: isOpen ? "#21262d" : "#1f6feb",
        border: isOpen ? "2px solid #30363d" : "none",
        color: "#fff", fontSize: 22,
        cursor: "pointer", boxShadow: "0 4px 16px rgba(0,0,0,0.5)",
        display: "flex", alignItems: "center", justifyContent: "center",
        transition: "all .2s",
      }}
    >
      {isOpen ? "×" : "🤖"}
      {/* Red dot badge when there's a pending question and panel is closed */}
      {!isOpen && hasPendingQuestion && (
        <span style={{
          position: "absolute", top: 6, right: 6,
          width: 10, height: 10, borderRadius: "50%",
          background: "#f85149", border: "2px solid #0d1117",
        }} />
      )}
    </button>
  );
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/ChatFab.jsx
git commit -m "feat(frontend): add ChatFab floating action button"
```

---

## Task 7: Integrate chat into MainViewer.jsx

**Files:**
- Modify: `frontend/src/MainViewer.jsx`

The key change: import the three new components/hook, instantiate `useChatStore` passing the existing state setters, and mount `<ChatFab>` + `<ChatPanel>` at the bottom of the JSX return.

Note: `MainViewer.jsx` uses `MODALITIES = ["T1", "T2", "DP"]` but the dataset uses `PD`. The `useChatStore` hook receives `setModality` — when the LLM resolves `modality: "PD"` and calls `setModality("PD")`, the filter pill won't highlight because the array says `"DP"`. Fix this in the same task by changing the array to `["T1", "T2", "PD"]` and verifying the existing `filter_volumes` call in `index_service.py` uses `.upper()` comparison so `"PD"` matches.

- [ ] **Step 1: Modify MainViewer.jsx**

At the top of `frontend/src/MainViewer.jsx`, add these imports after the existing ones:

```jsx
import ChatFab   from "./ChatFab";
import ChatPanel from "./ChatPanel";
import { useChatStore } from "./useChatStore";
```

Change line:
```jsx
const MODALITIES = ["T1", "T2", "DP"];
```
to:
```jsx
const MODALITIES = ["T1", "T2", "PD"];
```

Inside the `MainViewer` function body, after all the existing `useState`/`useEffect` declarations and before the `return`, add:

```jsx
const chat = useChatStore({
  setActiveClass,
  setModality,
  setNoise,
  setRf,
  setSelectedId,
});
```

At the very end of the JSX `return`, just before the closing `</div>` of the outer `div.outer-wrap` (after `<Footer />`), add:

```jsx
<ChatFab
  isOpen={chat.isOpen}
  hasPendingQuestion={chat.hasPendingQuestion}
  onClick={chat.isOpen ? chat.close : chat.open}
/>
<ChatPanel
  isOpen={chat.isOpen}
  messages={chat.messages}
  currentOptions={chat.currentOptions}
  isLoading={chat.isLoading}
  onSendMessage={chat.sendMessage}
  onSelectOption={chat.selectOption}
  onReset={chat.reset}
  onClose={chat.close}
/>
```

- [ ] **Step 2: Verify the dev server starts without errors**

```bash
cd "frontend"
npm run dev 2>&1 &
sleep 4
curl -s http://localhost:5173 | grep -c "html" || echo "server not yet ready"
```

Expected: `1` (HTML returned) or server running output without crashes.

- [ ] **Step 3: Commit**

```bash
git add frontend/src/MainViewer.jsx
git commit -m "feat(frontend): integrate chat FAB and panel into MainViewer dashboard"
```

---

## Task 8: End-to-end verification

- [ ] **Step 1: Start both servers**

Terminal 1 (backend):
```bash
cd "DataBase/api"
HF_API_KEY=your_key_here python -m flask run --port 5000
```

Terminal 2 (frontend):
```bash
cd "frontend"
npm run dev
```

- [ ] **Step 2: Verify manual filters still work**

Open http://localhost:5173. Click through class (Normal/MS), modality (T1/T2/PD), noise (0-9), RF (0/20/40) pills. The 3D canvas and 2D panels should update as before. Confirm nothing broke.

- [ ] **Step 3: Verify chat FAB opens**

Click the 🤖 button in the bottom-right corner. The `ChatPanel` should appear with a loading indicator, then the first question from Mistral (e.g., "¿Qué tipo de cerebro quieres explorar?") with option buttons (Normal / Esclerosis Múltiple).

- [ ] **Step 4: Complete the wizard with button clicks**

Click through all 4 options via buttons. On completion the volume should load — verify the manual filter pills update to match and the 3D viewer loads the new volume.

- [ ] **Step 5: Test text-free input**

Open the chat again (↺ reset first). Instead of clicking buttons, type "quiero ver una lesión de esclerosis múltiple con bastante ruido" and press Enter. Mistral should interpret and resolve `class: ms` + continue asking for missing params.

- [ ] **Step 6: Test out-of-range approximation**

Type "ruido del 50%" at any noise step. The system should respond with `pn=9` and include an approximation note in the message.

- [ ] **Step 7: Final commit**

```bash
git add -A
git commit -m "feat: asistente conversacional MRI con Mistral-7B — HU completa"
```

---

## Self-Review Checklist

**Spec coverage:**
- ✅ Chat FAB replegable en React → Tasks 5, 6, 7
- ✅ Indicador de carga → ChatPanel spinner (Task 5)
- ✅ Backend Flask captura texto → Task 3
- ✅ Llamada a HuggingFace Mistral-7B → Task 2
- ✅ LLM recibe parámetros válidos del dataset → System prompt en chat_service.py (Task 2)
- ✅ Mapeo al volumen más cercano → `approximate_params` + `build_volume_id` (Task 2)
- ✅ Actualización automática del visor 3D y paneles 2D → `useChatStore._applyResponse` llama a los setters (Task 4)
- ✅ Parámetro fuera de rango → aproximado con nota informativa (Task 2, test coverage)
- ✅ Filtros manuales intactos → solo se añaden componentes, no se modifica la lógica de filtros (Tasks 6, 7)
- ✅ Interacción Invertida (wizard guiado) → primer `_callBackend` con `messages=[]` dispara la primera pregunta (Task 4)

**Type consistency check:**
- `useChatStore` exports: `isOpen, hasPendingQuestion, messages, currentOptions, isLoading, resolvedParams, open, close, sendMessage, selectOption, reset` ✅ used identically in Task 7
- `ChatPanel` props: `isOpen, messages, currentOptions, isLoading, onSendMessage, onSelectOption, onReset, onClose` ✅ passed correctly in Task 7
- `ChatFab` props: `isOpen, hasPendingQuestion, onClick` ✅ passed correctly in Task 7
- `call_llm(messages, resolved_params)` signature defined in Task 2, used in Task 3 ✅
- `build_volume_id(params)` used in `chat_service.py` (Task 2) and tested in `test_chat_service.py` (Task 2) ✅
