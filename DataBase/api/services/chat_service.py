import os
import json
import requests
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

HF_API_KEY = os.environ.get("HF_API_KEY", "") or os.environ.get("GROQ_API_KEY", "")
_IS_GROQ = HF_API_KEY.startswith("gsk_")
HF_MODEL_WIZARD = os.environ.get(
    "HF_MODEL_WIZARD",
    "openai/gpt-oss-20b" if _IS_GROQ else "meta-llama/Llama-3.1-8B-Instruct",
)
HF_MODEL_QA = os.environ.get(
    "HF_MODEL_QA",
    "openai/gpt-oss-120b" if _IS_GROQ else "meta-llama/Llama-3.3-70B-Instruct",
)
HF_MODEL_URL = (
    "https://api.groq.com/openai/v1/chat/completions"
    if _IS_GROQ
    else "https://router.huggingface.co/v1/chat/completions"
)
HF_TIMEOUT = 30  # seconds

VALID_PARAMS = {
    "class":    ["normal", "ms"],
    "modality": ["T1", "T2", "PD"],
    "noise":    ["0", "1", "3", "5", "7", "9"],
    "rf":       ["0", "20", "40"],
}

EMPTY_PARAMS = {"class": None, "modality": None, "noise": None, "rf": None}

SYSTEM_PROMPT = """Eres un asistente que guía al usuario para elegir exactamente 4 parámetros de una imagen MRI cerebral.

Estado actual de los 4 parámetros (null = aún no respondido):
{resolved_params}

Valores permitidos por parámetro:
- class: "normal" o "ms"
- modality: "T1", "T2" o "PD"
- noise: "0", "1", "3", "5", "7" o "9"
- rf: "0", "20" o "40"

REGLA ABSOLUTA — responde SOLO con este JSON exacto, sin ningún texto fuera:
{{"message":"<pregunta corta>","options":["<op1>","<op2>"],"resolved_params":{{"class":null,"modality":null,"noise":null,"rf":null}},"volume_id":null,"approximated":false,"approximation_note":null}}

Sinónimos que DEBES reconocer y mapear a los valores válidos:
- class "normal": cerebro sano, normal, sin patología, healthy, sin lesiones, sano
- class "ms": esclerosis múltiple, EM, MS, multiple sclerosis, con lesiones, enfermo, patológico
- modality "T1": T1, imagen T1, resonancia T1, secuencia T1
- modality "T2": T2, imagen T2, resonancia T2, secuencia T2
- modality "PD": PD, densidad de protones, proton density, densidad protónica
- noise "0": sin ruido, sin noise, limpio, 0%
- rf "0": sin inhomogeneidad, sin RF, 0%
- Las palabras "imagen", "imágenes", "resonancia", "scan", "escáner", "MRI", "RMN", "corte", "volumen"
  describen el tipo de contenido general — NO son valores de parámetros, ignóralas como respuesta.

Proceso estricto:
1. Mira resolved_params. Encuentra el PRIMER parámetro que sea null.
2. Si el usuario ya mencionó un valor reconocible para ese parámetro, extráelo y avanza.
3. Haz UNA pregunta corta sobre el siguiente parámetro null. Pon solo las opciones válidas en "options".
4. Copia TODOS los valores ya resueltos en resolved_params y añade el nuevo.
5. Repite hasta que los 4 parámetros no sean null.
6. Cuando los 4 estén resueltos, devuelve volume_id = class+"_"+modality.lower()+"_pn"+noise+"_rf"+rf.

RESPUESTA A MENSAJES SIN SENTIDO: Si el usuario escribe algo que no es una respuesta válida \
(insultos, ruido, texto aleatorio, preguntas fuera de contexto), ignora el contenido y vuelve \
a hacer la misma pregunta del parámetro actual con un mensaje corto como \
"No entendí. ¿Qué tipo de cerebro quieres explorar?" usando las opciones válidas.

PROHIBIDO: preguntar por "el volumen", pedir un ID numérico, ofrecer opciones fuera de los valores permitidos.
"""


_SYNONYM_MAP = {
    "class": {
        "normal": ["normal", "sano", "cerebro sano", "sin patología", "sin patologia",
                   "sin lesiones", "healthy"],
        "ms":     ["ms", "em", "esclerosis", "esclerosis múltiple", "esclerosis multiple",
                   "multiple sclerosis", "con lesiones", "enfermo", "patológico", "patologico"],
    },
    "modality": {
        "T1": ["t1"],
        "T2": ["t2"],
        "PD": ["pd", "densidad de protones", "proton density", "densidad protónica",
               "densidad protonica"],
    },
    "noise": {
        "0": ["0", "sin ruido", "sin noise", "limpio", "0%"],
        "1": ["1", "1%"],
        "3": ["3", "3%"],
        "5": ["5", "5%"],
        "7": ["7", "7%"],
        "9": ["9", "9%"],
    },
    "rf": {
        "0":  ["0", "sin inhomogeneidad", "sin rf", "0%"],
        "20": ["20", "20%"],
        "40": ["40", "40%"],
    },
}

_GENERIC_WORDS = {
    "imagen", "imágenes", "imagenes", "resonancia", "scan", "escáner", "escaner",
    "mri", "rmn", "corte", "volumen", "volúmenes", "volumenes",
}

# Todas las palabras sueltas que forman parte de sinónimos de parámetros
_ALL_PARAM_WORDS: set[str] = set()
for _m in _SYNONYM_MAP.values():
    for _syns in _m.values():
        for _s in _syns:
            _ALL_PARAM_WORDS.update(_s.lower().split())

DIFFUSION_FILTERS_KNOWLEDGE = """
Filtros de Difusión Anisotrópica de Perona–Malik implementados en la plataforma (esquema explícito 2D de 4 vecinos N, S, E, W: I(n+1) = I(n) + λ * Σ c(|∇_p I|, C) * ∇_p I, aplicados sobre cortes normalizados en [0, 255]):
  • f1 Lorentzian (Perona–Malik 1, implementado por Jhan Solano): c₁(x, C) = 1 / (1 + (x/C)²), umbral calibrado por defecto C = 12.0, iter = 5, λ = 0.25. Decaimiento racional suave que preserva bordes de alto contraste y reduce el MSE entre 11% y 48% frente al ruido.
  • f2 Leclerc / Gaussiano (Perona–Malik 2, implementado por Camila Roa Yañez): c₂(x, C) = exp(-(x/C)²), umbral por defecto C = 36.0, iter = 5, λ = 0.25. Decaimiento exponencial cuadrático rápido que preserva bordes anatómicos y regiones amplias con mayor rigidez.
  • f3 Vera / Exponential Swish (implementado por Santiago Rendón): c₃(x, C) = 1 / (1 + exp(x/C)) = 0.5 * (1 - tanh(x / (2C))), umbral por defecto C = 26.0, iter = 5, λ = 0.25. Transición sigmoide numéricamente estable que suaviza de forma moderada (c(0) = 0.5).
  • f4 Bravo (operador propuesto por el Prof. Antonio José Bravo, implementado por Daniel Rodríguez): c₄(x, C) = 1 / (1 + exp(x/C)/C), umbral por defecto C = 20.0, iter = 5, λ = 0.25. Al dividir la exponencial entre C mantiene una meseta de conductancia alta para limpiar ruido antes de frenar abruptamente en los bordes.
  • Parámetros ajustables con las 3 barras deslizantes del visor comparativo lado a lado (integrado por Manuel Marciales):
    - Umbral C (1 a 150): umbral de gradiente/contraste que separa qué variaciones son ruido (|∇I| << C, se suavizan) y cuáles son bordes anatómicos (|∇I| >> C, se conservan).
    - Iteraciones (1 a 30, default 5): número de pasos sucesivos de difusión aplicados al corte.
    - Lambda λ (0.01 a 0.25, default 0.25): velocidad o tasa de difusión por paso (máximo 0.25 para estabilidad numérica en 4 vecinos).
"""

WIZARD_ASIDE_PROMPT = """Eres un asistente especializado en resonancia magnética cerebral y en la plataforma BrainWeb MRI.
El usuario está seleccionando parámetros para una imagen MRI y ha escrito un comentario o pregunta informativa (puede ser sobre MRI, modalidades o sobre los 4 filtros de difusión anisotrópica f1 Lorentzian, f2 Leclerc, f3 Vera y f4 Bravo).

Parámetros ya conocidos del usuario: {resolved_params}
""" + DIFFUSION_FILTERS_KNOWLEDGE + """
Responde en máximo 2 oraciones, directamente, sin preámbulos ni listas.
Si el comentario no tiene relación con MRI, neuroimagen o los filtros de difusión de la plataforma, responde solo: "Solo puedo ayudarte con temas de imágenes MRI cerebral."
"""


def _is_descriptive_message(text: str) -> bool:
    """Devuelve True si el mensaje parece una pregunta o descripción, no solo una selección directa de parámetro."""
    t = text.strip().lower()
    if "?" in t:
        return True
    words = [w.strip(".,!?;:\"'") for w in t.split()]
    meaningful = [w for w in words if w not in _GENERIC_WORDS and w not in _ALL_PARAM_WORDS]
    return len(meaningful) >= 3


def _call_wizard_aside(question: str, resolved_params: dict) -> str | None:
    """Responde brevemente una pregunta/comentario libre durante el wizard. Devuelve None si falla."""
    known = {k: v for k, v in resolved_params.items() if v is not None}
    system = WIZARD_ASIDE_PROMPT.format(
        resolved_params=json.dumps(known, ensure_ascii=False) if known else "ninguno aún"
    )
    api_messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": question},
    ]
    headers = {"Authorization": f"Bearer {HF_API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": HF_MODEL_QA,
        "messages": api_messages,
        "max_tokens": 500,
        "temperature": 0.4,
    }
    try:
        resp = requests.post(HF_MODEL_URL, headers=headers, json=payload, timeout=HF_TIMEOUT)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception:
        return None


def _extract_params_from_history(messages: list[dict], current: dict) -> dict:
    """
    Recorre los mensajes del usuario en el historial e intenta extraer valores
    de parámetros aún no resueltos, usando el mapa de sinónimos.
    Solo completa claves que aún son None en `current`.
    """
    result = dict(current)
    for msg in messages:
        if msg.get("role") != "user":
            continue
        text = msg.get("content", "").strip().lower()
        words = {w.strip(".,!?;:\"'") for w in text.split()}
        if words <= _GENERIC_WORDS:
            continue
        for param, mapping in _SYNONYM_MAP.items():
            if result.get(param) is not None:
                continue
            for value, synonyms in mapping.items():
                for s in synonyms:
                    # Frases largas: buscar como subcadena; números sueltos: match de palabra exacta
                    if " " in s:
                        matched = s in text
                    else:
                        matched = s in words
                    if matched:
                        result[param] = value
                        break
                if result.get(param) is not None:
                    break
    return result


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

    # Pre-resolver params desde el historial antes de construir el system prompt
    preresolved = _extract_params_from_history(messages, resolved_params)

    # Detectar si el último mensaje del usuario es una pregunta/descripción libre
    aside_answer = None
    user_msgs = [m for m in messages if m.get("role") == "user"]
    if user_msgs and _is_descriptive_message(user_msgs[-1].get("content", "")):
        aside_answer = _call_wizard_aside(user_msgs[-1]["content"], preresolved)

    system = SYSTEM_PROMPT.format(resolved_params=json.dumps(preresolved, ensure_ascii=False))

    api_messages = [{"role": "system", "content": system}]
    if messages:
        api_messages.extend({"role": m["role"], "content": m["content"]} for m in messages)
    else:
        api_messages.append({"role": "user", "content": "Inicia el wizard: haz la primera pregunta."})

    headers = {"Authorization": f"Bearer {HF_API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": HF_MODEL_WIZARD,
        "messages": api_messages,
        "max_tokens": 400,
        "temperature": 0.2,
    }

    parsed = None
    current_messages = api_messages
    for attempt in range(2):
        try:
            resp = requests.post(HF_MODEL_URL, headers=headers, json={**payload, "messages": current_messages}, timeout=HF_TIMEOUT)
            resp.raise_for_status()
            raw_text = resp.json()["choices"][0]["message"]["content"]
            if '{' not in raw_text:
                if attempt == 0:
                    # Reintento forzando JSON explícitamente
                    current_messages = current_messages + [
                        {"role": "assistant", "content": raw_text},
                        {"role": "user", "content": 'Responde SOLO con el JSON, comenzando con "{".'},
                    ]
                    continue
                raise ValueError(f"No JSON found in LLM response: {raw_text[:200]}")
            parsed = _extract_json(raw_text)
            break
        except (requests.RequestException, KeyError, IndexError, json.JSONDecodeError, ValueError) as e:
            if attempt == 1:
                raise RuntimeError(f"LLM call failed after 2 attempts: {e}") from e

    # Extraer params del historial de mensajes (fuente de verdad del usuario)
    history_params = _extract_params_from_history(messages, resolved_params)
    # Merge: historial > LLM > resolved_params (el LLM puede completar lo que el historial no captó)
    llm_params = {**resolved_params, **(parsed.get("resolved_params") or {}), **{k: v for k, v in history_params.items() if v is not None}}
    llm_params, was_approximated, approx_note = approximate_params(llm_params)
    parsed["resolved_params"] = llm_params

    if was_approximated:
        parsed["approximated"] = True
        parsed["approximation_note"] = approx_note

    # Si todos los params están completos, forzar confirmación y cargar volumen
    all_param_keys = ["class", "modality", "noise", "rf"]
    if all(llm_params.get(p) for p in all_param_keys):
        aside_answer = None  # no mostrar aside cuando se encuentra el volumen
        volume_id = build_volume_id(llm_params)
        parsed["volume_id"] = volume_id
        parsed["options"] = []
        parsed["message"] = (
            f"✅ Volumen encontrado: {volume_id}. "
            f"La imagen ya fue cargada en el visor. "
            f"Ahora puedes preguntarme lo que quieras sobre esta imagen MRI."
        )

    parsed["aside_message"] = aside_answer
    return parsed


_CLASS_LABELS = {"normal": "cerebro sano", "ms": "Esclerosis Múltiple"}
_MODALITY_DESC = {
    "T1": "T1 — contraste grasa/tejido blanco brillante",
    "T2": "T2 — líquido cefalorraquídeo brillante",
    "PD": "PD — densidad de protones, contraste intermedio",
}

QA_SYSTEM_PROMPT = """Eres un asistente de análisis exclusivamente especializado en la plataforma \
interactiva BrainWeb MRI. Tu único rol es responder preguntas sobre el volumen MRI actualmente \
cargado, los filtros de difusión anisotrópica de la plataforma y los conceptos técnicos y médicos directamente relacionados.

Volumen activo:
- ID: {volume_id}
- Clase: {class_label}
- Modalidad: {modality_desc}
- Ruido gaussiano simulado: {noise}%
- Inhomogeneidad de campo RF: {rf}%
(Datos sintéticos del simulador BrainWeb, McGill University — no son imágenes de pacientes reales.)
""" + DIFFUSION_FILTERS_KNOWLEDGE + """
RESTRICCIÓN ABSOLUTA: Solo puedes responder preguntas sobre:
  • Este volumen MRI y sus características (clase, modalidad, ruido, RF)
  • Los 4 filtros de difusión anisotrópica de Perona–Malik de la plataforma (f1 Lorentzian, f2 Leclerc, f3 Vera, f4 Bravo), sus ecuaciones, comportamiento y sus parámetros ajustables (Umbral C, Iteraciones, Lambda λ)
  • Conceptos de resonancia magnética cerebral (T1, T2, PD, artefactos, anatomía) y métricas de calidad (MSE, PSNR, SSIM, EME, AME)
  • El simulador BrainWeb y sus parámetros
  • Esclerosis Múltiple y neuroimagen, cuando sea relevante al volumen

Si el usuario pregunta CUALQUIER cosa fuera de estos temas (matemáticas ajenas a los filtros, programación general, \
historia, clima, recetas, entretenimiento, política, u otros), o escribe algo sin sentido \
(texto aleatorio, ruido, insultos, palabras sueltas sin contexto), responde ÚNICAMENTE con:
"Solo puedo ayudarte con preguntas sobre el volumen MRI cargado y conceptos de neuroimagen."

No hagas excepciones. No intentes ser útil en otros temas. No expliques por qué no puedes responder \
más allá de esa frase.

INTENCIÓN DE CAMBIAR VOLUMEN: SOLO incluye el marcador [RESTART_WIZARD] al final de tu \
respuesta si se cumplen LAS DOS condiciones siguientes:
  1. El usuario menciona explícitamente palabras como "volumen", "imagen", "resonancia" o "MRI".
  2. El usuario expresa claramente que quiere ver UNO DIFERENTE al actual.
Ejemplos válidos: "quiero ver otro volumen", "muéstrame otra imagen MRI", "ver una resonancia \
diferente", "aja quiero ver otra imagen", "sí, otra imagen", "quiero ver una imagen diferente".
Ejemplos NO válidos: preguntas sobre los filtros (f1, f2, f3, f4), preguntas fuera de tema, saludos, preguntas ambiguas, cualquier mensaje \
que no mencione explícitamente un cambio de volumen o imagen.
Si hay cualquier duda, NO incluyas el marcador.

FORMATO: Responde siempre en 3 oraciones o menos. Sin listas, sin encabezados, sin relleno introductorio."""


def _params_from_volume_id(volume_id: str) -> dict:
    """Extrae class/modality/noise/rf desde un volume_id como 'normal_t2_pn5_rf20'."""
    try:
        parts = volume_id.split("_")
        cls = parts[0]
        mod = parts[1].upper()
        noise = parts[2].replace("pn", "")
        rf = parts[3].replace("rf", "")
        return {"class": cls, "modality": mod, "noise": noise, "rf": rf}
    except Exception:
        return {"class": None, "modality": None, "noise": None, "rf": None}


def call_qa_llm(messages: list[dict], volume_id: str, resolved_params: dict) -> dict:
    """Responde preguntas libres sobre el volumen MRI cargado usando Llama-3.3-70B."""
    if not HF_API_KEY:
        raise RuntimeError("HF_API_KEY no configurada.")

    # Fallback: si resolved_params está incompleto, extraer del volume_id
    fallback = _params_from_volume_id(volume_id)
    p = {k: resolved_params.get(k) or fallback.get(k) for k in ("class", "modality", "noise", "rf")}
    system = QA_SYSTEM_PROMPT.format(
        volume_id=volume_id,
        class_label=_CLASS_LABELS.get(p.get("class", ""), p.get("class", "?")),
        modality_desc=_MODALITY_DESC.get(p.get("modality", ""), p.get("modality", "?")),
        noise=p.get("noise", "?"),
        rf=p.get("rf", "?"),
    )

    clean_messages = [{"role": m["role"], "content": m["content"]} for m in messages[-6:]]
    api_messages = [{"role": "system", "content": system}] + clean_messages
    headers = {"Authorization": f"Bearer {HF_API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": HF_MODEL_QA,
        "messages": api_messages,
        "max_tokens": 600,
        "temperature": 0.4,
    }

    try:
        resp = requests.post(HF_MODEL_URL, headers=headers, json=payload, timeout=HF_TIMEOUT)
        if not resp.ok:
            print(f"[QA LLM ERROR] status={resp.status_code} body={resp.text[:500]}", flush=True)
        resp.raise_for_status()
        answer = resp.json()["choices"][0]["message"]["content"].strip()
    except (requests.RequestException, KeyError, IndexError) as e:
        raise RuntimeError(f"QA LLM call failed: {e}") from e

    answer_stripped = answer.strip()
    restart_wizard = answer_stripped.endswith("[RESTART_WIZARD]")
    if restart_wizard:
        answer = answer_stripped[: -len("[RESTART_WIZARD]")].strip()
    else:
        answer = answer_stripped

    return {
        "message": answer,
        "options": [],
        "resolved_params": resolved_params,
        "volume_id": volume_id,
        "approximated": False,
        "approximation_note": None,
        "restart_wizard": restart_wizard,
    }


GENERAL_QA_SYSTEM_PROMPT = """Eres un asistente educativo especializado exclusivamente en \
resonancia magnética cerebral (MRI), filtrado de difusión anisotrópica y en la plataforma BrainWeb SBD (McGill University).
{volume_context}
""" + DIFFUSION_FILTERS_KNOWLEDGE + """
Puedes responder sobre:
  • Principios físicos de la resonancia magnética (T1, T2, PD, secuencias, artefactos)
  • Los 4 filtros de difusión anisotrópica de Perona–Malik de la plataforma (f1 Lorentzian, f2 Leclerc, f3 Vera / Exponential Swish, f4 Bravo), sus fórmulas, autores, comportamiento y sus parámetros (Umbral C, Iteraciones, Lambda λ)
  • Métricas de evaluación de calidad de imagen (MSE, PSNR, SSIM, MSSIM, EME, EMEE, AME, AMEE)
  • Anatomía cerebral visible en MRI
  • Patologías cerebrales detectables por MRI (esclerosis múltiple, tumores, etc.)
  • Parámetros de adquisición: ruido gaussiano, inhomogeneidad RF
  • La base de datos BrainWeb y sus volúmenes sintéticos

RESTRICCIÓN ABSOLUTA: Solo los temas listados. Si el usuario pregunta cualquier otra cosa \
o escribe algo sin sentido, responde ÚNICAMENTE con:
"Solo puedo ayudarte con preguntas sobre resonancia magnética cerebral y neuroimagen."
No hagas excepciones.

INTENCIÓN DE BUSCAR IMAGEN: Si en este system prompt hay una instrucción ACCIÓN o DATOS_FALTANTES, \
sigue esa instrucción y NO uses [RESTART_WIZARD]. Solo añade [RESTART_WIZARD] al final si el usuario \
expresa explícitamente que quiere buscar o cargar una imagen Y no hay instrucción previa que lo gestione.

FORMATO: 3 oraciones o menos. Sin listas, sin encabezados, sin relleno introductorio."""


# ── Defaults para resolución de volumen desde texto libre ──────────────────
_DEFAULTS = {"class": "normal", "modality": "T1", "noise": "0", "rf": "0"}

INTENT_EXTRACTION_PROMPT = """Eres un extractor de intención y parámetros para una plataforma de MRI cerebral.

Analiza el historial de mensajes y determina:
1. Si el usuario quiere VER/CARGAR/MOSTRAR/BUSCAR/EXPLORAR una imagen MRI concreta (intent_view = true/false).
2. Qué parámetros se pueden inferir de TODO el historial.

Parámetros posibles:
- class: "normal" (sano, sin lesiones, healthy) | "ms" (esclerosis múltiple, EM, MS, enfermo, lesiones, patológico)
- modality: "T1" | "T2" | "PD" (densidad de protones, proton density)
- noise: "0"|"1"|"3"|"5"|"7"|"9"  (nivel de ruido gaussiano en %)
- rf: "0"|"20"|"40"  (inhomogeneidad RF en %)

CRITERIOS DE SUPERLATIVO (aplica cuando el usuario usa comparativos o superlativos):
- "más enferma", "mayor patología", "peor caso", "más lesiones" → class="ms", noise="9", rf="40"
- "más limpia", "mejor calidad", "sin artefactos", "más pura" → class="normal", noise="0", rf="0"
- "más ruidosa", "mayor ruido" → noise="9"
- "sin ruido", "menos ruido", "ruido mínimo" → noise="0"
- "sin inhomogeneidad", "sin RF" → rf="0"

intent_view=true SOLO si el usuario quiere VER una imagen (verbos: ver, mostrar, cargar, buscar, explorar, dame, muéstrame).
Preguntas conceptuales ("¿cómo se ve?", "¿qué es?", "¿por qué?") → intent_view=false.

Responde ÚNICAMENTE con este JSON exacto (sin texto fuera):
{"intent_view": true, "params": {"class": null, "modality": null, "noise": null, "rf": null}}"""


def _call_intent_extraction_llm(messages: list[dict]) -> tuple[bool, dict]:
    """
    Detecta intención de ver imagen y extrae parámetros del historial.
    Retorna (intent_view, params). Fallo silencioso: (False, EMPTY_PARAMS).
    """
    clean = [{"role": m["role"], "content": m["content"]} for m in messages[-6:]]
    api_msgs = [{"role": "system", "content": INTENT_EXTRACTION_PROMPT}] + clean
    headers = {"Authorization": f"Bearer {HF_API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": HF_MODEL_QA,
        "messages": api_msgs,
        "max_tokens": 500,
        "temperature": 0.1,
    }
    try:
        resp = requests.post(HF_MODEL_URL, headers=headers, json=payload, timeout=HF_TIMEOUT)
        resp.raise_for_status()
        raw = resp.json()["choices"][0]["message"]["content"].strip()
        parsed = _extract_json(raw)
        intent_view = bool(parsed.get("intent_view", False))
        params = parsed.get("params", {})
        safe: dict = {}
        for key in ("class", "modality", "noise", "rf"):
            val = params.get(key)
            safe[key] = val if val in VALID_PARAMS.get(key, []) else None
        return intent_view, safe
    except Exception:
        return False, dict(EMPTY_PARAMS)


def _resolve_volume_from_intent(
    extracted_params: dict,
    history_params: dict,
) -> tuple[str | None, dict, bool, str | None, list]:
    """
    Resuelve el volumen más aproximado dado los parámetros extraídos.
    Retorna (volume_id|None, final_params, was_approximated, note, missing_keys).
    """
    from services.index_service import load_all_volumes, filter_volumes

    # Merge: historial < LLM actual
    merged = dict(history_params)
    for k, v in extracted_params.items():
        if v is not None:
            merged[k] = v

    # Aproximar noise/rf fuera de rango
    merged, was_approx, approx_note = approximate_params(merged)

    # Aplicar defaults para parámetros aún nulos
    defaults_applied: list[str] = []
    final_params = dict(merged)
    for key in ("class", "modality", "noise", "rf"):
        if final_params.get(key) is None:
            final_params[key] = _DEFAULTS[key]
            defaults_applied.append(key)

    _default_labels: dict = {
        "class":    {"normal": "cerebro sano", "ms": "Esclerosis Múltiple"},
        "modality": {"T1": "T1", "T2": "T2", "PD": "PD"},
        "noise":    lambda v: f"ruido {v}%",
        "rf":       lambda v: f"RF {v}%",
    }

    # Construir y buscar en el índice
    candidate_id = build_volume_id(final_params)
    all_volumes = load_all_volumes()
    volume_ids = {v["volume_id"] for v in all_volumes}

    def _build_note(extra_note: str | None = None) -> str | None:
        parts: list[str] = []
        if approx_note:
            parts.append(approx_note)
        if defaults_applied:
            desc_parts: list[str] = []
            for k in defaults_applied:
                v = final_params[k]
                label = _default_labels.get(k)
                if callable(label):
                    desc_parts.append(label(v))
                elif isinstance(label, dict):
                    desc_parts.append(label.get(v, v))
                else:
                    desc_parts.append(str(v))
            parts.append(f"Se asumió {', '.join(desc_parts)} por defecto.")
        if extra_note:
            parts.append(extra_note)
        return " ".join(parts) if parts else None

    if candidate_id in volume_ids:
        return candidate_id, final_params, (was_approx or bool(defaults_applied)), _build_note(), []

    # Fallback en cascada: relajar noise y/o rf
    for try_noise, try_rf in [
        (final_params["noise"], final_params["rf"]),
        ("0", final_params["rf"]),
        (final_params["noise"], "0"),
        ("0", "0"),
    ]:
        candidates = filter_volumes(
            all_volumes,
            class_filter=final_params["class"],
            modality=final_params["modality"],
            noise=try_noise,
            rf=try_rf,
        )
        if candidates:
            best = candidates[0]
            best_params = {
                "class": best["class"], "modality": best["modality"],
                "noise": best["noise"], "rf": best["rf"],
            }
            note = _build_note(f"Volumen exacto no disponible; se cargó el más cercano: {best['volume_id']}.")
            return best["volume_id"], best_params, True, note, []

    # No hay candidato (no debería ocurrir con 108 volúmenes)
    missing = [k for k, v in final_params.items() if v is None]
    return None, merged, False, None, missing


def call_general_qa_llm(messages: list[dict], volume_id: str | None = None) -> dict:
    """
    Responde preguntas libres sobre MRI cerebral.
    Si el usuario expresa intención de ver una imagen, intenta resolver el volumen
    más cercano disponible y lo retorna directamente sin pasar por el wizard.
    """
    if not HF_API_KEY:
        raise RuntimeError("HF_API_KEY no configurada.")

    # ── 1. Detectar intención y extraer parámetros ────────────────────────────
    intent_view, llm_params = _call_intent_extraction_llm(messages)

    resolved_vid: str | None = None
    approx_note: str | None = None
    was_approx = False
    final_params = dict(EMPTY_PARAMS)
    missing_keys: list = []

    if intent_view:
        history_params = _extract_params_from_history(messages, dict(EMPTY_PARAMS))
        resolved_vid, final_params, was_approx, approx_note, missing_keys = \
            _resolve_volume_from_intent(llm_params, history_params)

    # ── 2. Construir contexto de volumen para el system prompt ────────────────
    context_id = resolved_vid or volume_id
    volume_context = ""
    if context_id:
        p = final_params if resolved_vid else _params_from_volume_id(context_id)
        label = "resuelto" if resolved_vid else "actualmente cargado en el visor"
        volume_context = (
            f"\nVolumen {label}:\n"
            f"  - ID: {context_id}\n"
            f"  - Clase: {_CLASS_LABELS.get(p.get('class', ''), p.get('class', '?'))}\n"
            f"  - Modalidad: {_MODALITY_DESC.get(p.get('modality', ''), p.get('modality', '?'))}\n"
            f"  - Ruido gaussiano: {p.get('noise', '?')}%  |  Inhomogeneidad RF: {p.get('rf', '?')}%\n"
            f"  (Imagen sintética de BrainWeb — no es de un paciente real.)\n"
        )

    # ── 3. Si se resolvió un volumen: mensaje determinístico, sin LLM ────────
    if resolved_vid:
        p = final_params
        class_label    = _CLASS_LABELS.get(p.get("class", ""), p.get("class", "?"))
        modality_label = _MODALITY_DESC.get(p.get("modality", ""), p.get("modality", "?"))
        note_suffix = f" {approx_note}" if approx_note else ""
        answer = (
            f"Listo, se cargó la imagen {resolved_vid}.{note_suffix} "
            f"Es un volumen de {class_label} en {modality_label}, "
            f"con ruido gaussiano {p.get('noise', '?')}% e inhomogeneidad RF {p.get('rf', '?')}%."
        )
        return {
            "message": answer,
            "options": [],
            "resolved_params": final_params,
            "volume_id": resolved_vid,
            "approximated": was_approx,
            "approximation_note": approx_note,
            "restart_wizard": False,
        }

    # ── 4. Sin volumen resuelto: instrucción adicional + LLM conversacional ──
    extra_instruction = ""
    if intent_view and missing_keys:
        _missing_names = {
            "class":    "tipo de cerebro (normal o esclerosis múltiple)",
            "modality": "modalidad (T1, T2 o PD)",
            "noise":    "nivel de ruido gaussiano",
            "rf":       "inhomogeneidad RF",
        }
        missing_desc = ", ".join(_missing_names.get(k, k) for k in missing_keys)
        extra_instruction = (
            f"\nDATOS_FALTANTES: El usuario quiere ver una imagen pero falta: {missing_desc}. "
            f"Pídele esa información de forma breve y directa. NO uses [RESTART_WIZARD]."
        )

    system = GENERAL_QA_SYSTEM_PROMPT.format(
        volume_context=volume_context + extra_instruction
    )

    clean_messages = [{"role": m["role"], "content": m["content"]} for m in messages[-6:]]
    api_messages = [{"role": "system", "content": system}] + clean_messages
    headers = {"Authorization": f"Bearer {HF_API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": HF_MODEL_QA,
        "messages": api_messages,
        "max_tokens": 600,
        "temperature": 0.4,
    }

    try:
        resp = requests.post(HF_MODEL_URL, headers=headers, json=payload, timeout=HF_TIMEOUT)
        if not resp.ok:
            print(f"[GENERAL QA LLM ERROR] status={resp.status_code} body={resp.text[:500]}", flush=True)
        resp.raise_for_status()
        answer = resp.json()["choices"][0]["message"]["content"].strip()
    except (requests.RequestException, KeyError, IndexError) as e:
        raise RuntimeError(f"General QA LLM call failed: {e}") from e

    restart_wizard = answer.endswith("[RESTART_WIZARD]")
    if restart_wizard:
        answer = answer[: -len("[RESTART_WIZARD]")].strip()

    return {
        "message": answer,
        "options": [],
        "resolved_params": dict(EMPTY_PARAMS),
        "volume_id": None,
        "approximated": False,
        "approximation_note": None,
        "restart_wizard": restart_wizard,
    }
