import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

HF_API_KEY = os.environ.get("HF_API_KEY", "")
HF_MODEL = "meta-llama/Llama-3.1-8B-Instruct"
HF_MODEL_URL = "https://router.huggingface.co/v1/chat/completions"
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
    result = {k: str(v) if v is not None else None for k, v in params.items()}
    approximated = False
    notes = []

    # Aproximar noise (numérico)
    if result.get("noise") is not None:
        valid_noises = [int(n) for n in VALID_PARAMS["noise"]]
        original_noise = result["noise"]
        try:
            requested = float(original_noise)
            closest = min(valid_noises, key=lambda x: abs(x - requested))
            closest_str = str(closest)
            if closest_str != original_noise:
                notes.append(f"Ruido {original_noise}% no disponible, se usó {closest_str}%.")
                result["noise"] = closest_str
                approximated = True
        except (ValueError, TypeError):
            result["noise"] = "0"
            approximated = True
            notes.append(f"Ruido '{original_noise}' no reconocido, se usó 0%.")

    # Aproximar rf (numérico)
    if result.get("rf") is not None:
        valid_rfs = [int(r) for r in VALID_PARAMS["rf"]]
        original_rf = result["rf"]
        try:
            requested = float(original_rf)
            closest = min(valid_rfs, key=lambda x: abs(x - requested))
            closest_str = str(closest)
            if closest_str != original_rf:
                notes.append(f"RF {original_rf}% no disponible, se usó {closest_str}%.")
                result["rf"] = closest_str
                approximated = True
        except (ValueError, TypeError):
            result["rf"] = "0"
            approximated = True
            notes.append(f"RF '{original_rf}' no reconocido, se usó 0%.")

    # Validar class y modality (categóricos — no aproximar, informar y nullificar)
    if result.get("class") not in (VALID_PARAMS["class"] + [None]):
        notes.append(f"Clase '{result['class']}' no válida, se ignoró.")
        result["class"] = None
        approximated = True
    if result.get("modality") not in (VALID_PARAMS["modality"] + [None]):
        notes.append(f"Modalidad '{result['modality']}' no válida, se ignoró.")
        result["modality"] = None
        approximated = True

    note = " ".join(notes) if notes else None
    return result, approximated, note


def build_volume_id(params: dict) -> str:
    """Construye el volume_id desde params completos."""
    return (
        f"{params['class']}_{params['modality'].lower()}"
        f"_pn{params['noise']}_rf{params['rf']}"
    )


def _extract_json(text: str) -> dict:
    """Extrae el primer bloque JSON balanceado del texto del LLM."""
    start = text.find('{')
    if start == -1:
        raise ValueError(f"No JSON found in LLM response: {text[:200]}")
    depth = 0
    for i, ch in enumerate(text[start:], start):
        if ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                return json.loads(text[start:i + 1])
    raise ValueError(f"Unbalanced JSON in LLM response: {text[:200]}")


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

    # Formato estándar Mistral Instruct: system prompt se adjunta al primer mensaje de usuario
    if messages and messages[0]["role"] == "user":
        first_user = f"{system}\n\n{messages[0]['content']}"
        remaining = messages[1:]
    else:
        # Sin mensajes de usuario aún: usar prompt de inicio del wizard
        first_user = f"{system}\n\nInicia el wizard: haz la primera pregunta."
        remaining = messages

    prompt_parts = [f"<s>[INST] {first_user} [/INST]"]
    for msg in remaining:
        if msg["role"] == "user":
            prompt_parts.append(f"[INST] {msg['content']} [/INST]")
        else:
            prompt_parts.append(msg["content"])

    full_prompt = "\n".join(prompt_parts)

    headers = {"Authorization": f"Bearer {HF_API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": HF_MODEL,
        "messages": [{"role": "user", "content": full_prompt}],
        "max_tokens": 400,
        "temperature": 0.2,
    }

    parsed = None
    for attempt in range(2):
        try:
            resp = requests.post(HF_MODEL_URL, headers=headers, json=payload, timeout=HF_TIMEOUT)
            resp.raise_for_status()
            raw_text = resp.json()["choices"][0]["message"]["content"]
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
    all_param_keys = ["class", "modality", "noise", "rf"]
    if all(llm_params.get(p) for p in all_param_keys):
        parsed["volume_id"] = build_volume_id(llm_params)
        parsed["options"] = []

    return parsed
