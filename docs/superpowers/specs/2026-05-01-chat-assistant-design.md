# Diseño: Asistente Conversacional para Navegación de Volúmenes MRI

**Fecha:** 2026-05-01  
**Autor:** Stivenson Rincon  
**Estado:** Aprobado para implementación

---

## Contexto

El dashboard actual (`MainViewer.jsx`) permite seleccionar volúmenes MRI mediante filtros manuales técnicos (clase, modalidad, nivel de ruido, RF). Esto funciona bien para usuarios expertos, pero resulta intimidante para estudiantes de medicina o investigadores sin background en física de MRI que no conocen la diferencia entre T1/T2/PD o qué significa "RF inhomogeneity".

La HU propone añadir un asistente conversacional que permita describir en lenguaje natural lo que se quiere ver ("cerebro sano en T2 con poco ruido") y que el sistema seleccione automáticamente el volumen más adecuado de los 108 disponibles. **Los filtros manuales existentes se conservan intactos** — el chat es una entrada alternativa para el mismo estado de visualización.

---

## Principio central: Dos caminos, un solo estado

```
Usuario experto  →  filtros manuales existentes ──┐
                                                    ├──→ volume state → visor 3D + paneles 2D
Usuario nuevo    →  chat FAB + wizard  ─────────────┘
```

El chat, al resolver un volumen, actualiza exactamente el mismo estado que los filtros manuales (`selectedVolumeId`, `selectedClass`, `selectedModality`, `selectedNoise`, `selectedRf` en `MainViewer.jsx`). No hay duplicación de lógica de visualización.

---

## Dataset: espacio de parámetros

108 volúmenes = 2 clases × 3 modalidades × 6 niveles de ruido × 3 niveles de RF.

| Parámetro | Valores válidos |
|-----------|----------------|
| `class`   | `normal`, `ms` |
| `modality`| `T1`, `T2`, `PD` |
| `noise`   | `0`, `1`, `3`, `5`, `7`, `9` (%) |
| `rf`      | `0`, `20`, `40` (%) |

ID de volumen: `{class}_{modality_lower}_pn{noise}_rf{rf}` (ej: `normal_t2_pn3_rf20`)

---

## Arquitectura

### Frontend — nuevos componentes

#### `ChatFab.jsx`
Botón circular fijo (`position: fixed; bottom: 24px; right: 24px; z-index: 1000`). Alterna la visibilidad del `ChatPanel`. Muestra un badge de punto rojo cuando hay una pregunta pendiente del asistente.

#### `ChatPanel.jsx`
Popover que aparece anclado al FAB (bottom-right). Dimensiones: 340px × 480px en desktop, full-width en móvil. Contiene:
- **Header:** "Asistente MRI" + botón de cerrar (×)
- **Historial de mensajes:** burbujas diferenciadas usuario (derecha, azul) / asistente (izquierda, gris)
- **Área de opciones:** botones pill horizontales cuando el asistente propone opciones guiadas (interacción invertida)
- **Input de texto:** siempre visible al pie — el usuario puede saltarse el wizard en cualquier momento escribiendo libremente
- **Indicador de carga:** spinner mientras espera respuesta de HuggingFace

#### `useChatStore.js` (hook)
Estado local del chat:
```js
{
  messages: [],          // [{role: "user"|"assistant", content: "..."}]
  resolvedParams: {      // parámetros confirmados hasta el momento
    class: null,
    modality: null,
    noise: null,
    rf: null
  },
  isLoading: false,
  currentOptions: [],    // botones a mostrar (vacío = solo input libre)
  isOpen: false
}
```

Expone:
- `sendMessage(text)` — envía un mensaje de texto libre
- `selectOption(option)` — envía un clic en un botón de opción
- `reset()` — reinicia la conversación
- `open() / close()` — controla visibilidad

#### Integración con `MainViewer.jsx`
`useChatStore` recibe por props los setters del estado de `MainViewer` (no se usa Context para evitar complejidad innecesaria):
- `setSelectedClass`, `setSelectedModality`, `setSelectedNoise`, `setSelectedRf`

Cuando llega un `volume_id` en la respuesta del backend, el hook llama a estos setters para sincronizar los filtros manuales con la selección del chat. El usuario ve los filtros actualizarse visualmente.

---

### Backend — nuevo endpoint y servicio

#### `POST /api/chat`

**Ubicación:** `DataBase/api/routes/chat.py` (nuevo Blueprint `chat_bp`, registrado en `app.py`)

**Request:**
```json
{
  "messages": [
    {"role": "user", "content": "quiero ver un cerebro sano"},
    {"role": "assistant", "content": "¿Qué modalidad prefieres: T1, T2 o PD?"},
    {"role": "user", "content": "T2"}
  ],
  "resolved_params": {
    "class": "normal",
    "modality": null,
    "noise": null,
    "rf": null
  }
}
```

**Response exitosa:**
```json
{
  "message": "¿Qué nivel de ruido prefieres?",
  "options": ["Sin ruido (0%)", "Poco (1%)", "Moderado (3%)", "Alto (5%)", "Muy alto (7%)", "Máximo (9%)"],
  "resolved_params": {
    "class": "normal",
    "modality": "T2",
    "noise": null,
    "rf": null
  },
  "volume_id": null,
  "approximated": false,
  "approximation_note": null
}
```

**Response con volumen resuelto (todos los params completos):**
```json
{
  "message": "Encontré el volumen: cerebro normal, T2, ruido 3%, RF 20%.",
  "options": [],
  "resolved_params": {"class": "normal", "modality": "T2", "noise": "3", "rf": "20"},
  "volume_id": "normal_t2_pn3_rf20",
  "approximated": false,
  "approximation_note": null
}
```

**Response con aproximación (parámetro fuera de rango):**
```json
{
  "message": "No existe ruido extremo. Cargué el nivel máximo disponible: 9%.",
  "options": [],
  "resolved_params": {"class": "normal", "modality": "T2", "noise": "9", "rf": "0"},
  "volume_id": "normal_t2_pn9_rf0",
  "approximated": true,
  "approximation_note": "El ruido solicitado supera el máximo disponible (9%). Se usó pn=9."
}
```

**Response de error:**
```json
{
  "error": "HuggingFace API unavailable",
  "message": "No pude conectar con el asistente. Intenta de nuevo."
}
```

#### `DataBase/api/services/chat_service.py` (nuevo)

Responsabilidades:
1. Construir el prompt de sistema para Mistral con el contexto del dataset
2. Llamar a `api-inference.huggingface.co/models/mistralai/Mistral-7B-Instruct-v0.3`
3. Parsear la respuesta JSON del LLM
4. Validar y aproximar los parámetros al espacio válido
5. Retornar el response estructurado

#### Prompt de sistema a Mistral

```
Eres un asistente especializado en imágenes MRI del cerebro. Tu tarea es ayudar al usuario a seleccionar un volumen MRI de una base de datos con exactamente 108 volúmenes.

Los parámetros válidos son:
- clase: "normal" (cerebro sano) o "ms" (Esclerosis Múltiple)
- modalidad: "T1", "T2", "PD" (Densidad de Protones)
- ruido: 0, 1, 3, 5, 7, 9 (porcentaje de ruido agregado)
- rf: 0, 20, 40 (porcentaje de inhomogeneidad de campo RF)

Estado actual de parámetros resueltos: {resolved_params}
Historial de conversación: {messages}

Instrucciones:
1. Haz UNA SOLA pregunta a la vez sobre el siguiente parámetro desconocido.
2. Cuando el usuario dé texto libre, interpreta y extrae el parámetro más probable.
3. Si el valor pedido está fuera del rango válido, aproxima al más cercano e infórmalo.
4. Cuando todos los parámetros estén resueltos, retorna el volume_id.
5. Responde SIEMPRE con JSON válido con este schema exacto:
{
  "message": "texto para mostrar al usuario",
  "options": ["opción1", "opción2"],
  "resolved_params": {"class": ..., "modality": ..., "noise": ..., "rf": ...},
  "volume_id": null | "string",
  "approximated": false | true,
  "approximation_note": null | "string"
}
```

#### Autenticación HuggingFace

La API key se lee de la variable de entorno `HF_API_KEY`. En desarrollo local se usa `python-dotenv` con un archivo `.env` (ignorado en `.gitignore`). En Railway se configura como variable de entorno en el panel del proyecto.

```python
# DataBase/api/services/chat_service.py
import os
HF_API_KEY = os.environ.get("HF_API_KEY")
HF_MODEL_URL = "https://api-inference.huggingface.co/models/mistralai/Mistral-7B-Instruct-v0.3"
# Nota: verificar el ID exacto en https://huggingface.co/mistralai — puede ser v0.1, v0.2 o v0.3 según disponibilidad en Inference API
```

---

## Archivos a crear / modificar

| Archivo | Acción |
|---------|--------|
| `frontend/src/ChatFab.jsx` | Crear |
| `frontend/src/ChatPanel.jsx` | Crear |
| `frontend/src/useChatStore.js` | Crear |
| `frontend/src/MainViewer.jsx` | Modificar — integrar `ChatFab` + exponer setters al hook |
| `DataBase/api/routes/chat.py` | Crear |
| `DataBase/api/services/chat_service.py` | Crear |
| `DataBase/api/app.py` | Modificar — registrar `chat_bp` |
| `DataBase/api/requirements.txt` | Modificar — agregar `requests`, `python-dotenv` |
| `.env.example` | Crear — plantilla de variables de entorno |
| `.gitignore` | Modificar — agregar `.env` si no está |

---

## Manejo de errores y casos borde

| Caso | Comportamiento |
|------|---------------|
| HuggingFace API caída o timeout (>10s) | Mostrar mensaje de error en el chat: "No pude conectar con el asistente. Intenta de nuevo." |
| LLM retorna JSON inválido | El `chat_service` reintenta 1 vez; si falla, retorna error al frontend |
| Usuario pide parámetro fuera de rango | Aproximar al valor válido más cercano + informar en `approximation_note` |
| Usuario escribe en idioma diferente al español | Mistral maneja multilenguaje — el prompt acepta cualquier idioma |
| `HF_API_KEY` no configurada | El endpoint retorna 503 con mensaje claro |

---

## Verificación end-to-end

1. **Backend:** `cd DataBase/api && python -m flask run` → `curl -X POST http://localhost:5000/api/chat -H "Content-Type: application/json" -d '{"messages":[],"resolved_params":{"class":null,"modality":null,"noise":null,"rf":null}}'` debe retornar la primera pregunta del wizard.

2. **Frontend:** `cd frontend && npm run dev` → Abrir http://localhost:5173 → Clicar el FAB (💬) en la esquina inferior derecha → El chat debe abrirse con la primera pregunta del asistente.

3. **Flujo completo:** Completar el wizard hasta obtener un `volume_id` → Los filtros manuales deben actualizarse visualmente → El visor 3D y los paneles 2D deben cargar el nuevo volumen.

4. **Texto libre:** En cualquier paso del wizard, escribir texto en el input (ej: "quiero ver lesiones de esclerosis con mucho ruido") → El asistente debe interpretar y continuar el wizard con los parámetros extraídos.

5. **Aproximación:** Escribir "ruido extremo del 50%" → El sistema debe retornar `pn=9` con `approximated: true` y una nota explicativa.

6. **Compatibilidad:** Verificar que los filtros manuales siguen funcionando independientemente del chat.
