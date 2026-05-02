# Diseño: Segundo mensaje post-wizard y reinicio del wizard con historial

**Fecha:** 2026-05-02  
**Estado:** Aprobado

## Resumen

Después de que el wizard carga exitosamente un volumen, el asistente emite un segundo mensaje con delay sugiriendo al usuario qué hacer a continuación: preguntar sobre el volumen cargado o explorar otra imagen. El usuario puede reiniciar el wizard mediante un botón explícito o escribiendo libremente su intención. El historial del chat se conserva al reiniciar.

---

## Contexto

El flujo actual termina con un único mensaje de éxito:
> "✅ Volumen encontrado: ms_t2_pn3_rf20. La imagen ya fue cargada en el visor. Ahora puedes preguntarme lo que quieras sobre esta imagen MRI."

A partir de ese punto el chat entra en modo QA. No existe ninguna sugerencia explícita de que el usuario puede explorar otro volumen, ni un camino claro para reiniciar el wizard sin perder el historial.

---

## Alcance

- **`frontend/src/useChatStore.js`** — segundo mensaje con delay, `restartWizard()`, lectura de `restart_wizard`
- **`DataBase/api/services/chat_service.py`** — instrucción `[RESTART_WIZARD]` en system prompt del QA
- **`DataBase/api/routes/chat.py`** — extracción del marcador y campo `restart_wizard` en la respuesta

Sin cambios en: `ChatPanel.jsx`, `chat_service.py` (modo wizard), contrato del payload enviado al backend.

---

## Diseño

### 1. Segundo mensaje automático (frontend)

**Archivo:** `frontend/src/useChatStore.js` — función `_applyResponse()`

Cuando se recibe `data.volume_id` en la respuesta del backend:

1. Se inserta el mensaje de éxito actual (sin cambios).
2. Se programa un `setTimeout` de **800 ms** que inserta un segundo mensaje local:

```js
{
  role: 'assistant',
  content: '¿Qué quieres hacer ahora? Puedes preguntarme algo sobre este volumen o explorar otra imagen.',
  options: ['Ver otro volumen']
}
```

3. El mensaje se agrega directamente al estado `messages` — no pasa por el backend.
4. `ChatPanel.jsx` ya renderiza `options` como botones pill; no requiere cambios en la UI.

Este segundo mensaje aparece **cada vez** que el wizard completa exitosamente (no solo la primera vez).

---

### 2. Botón "Ver otro volumen"

Cuando el usuario hace clic en la opción `"Ver otro volumen"` del segundo mensaje, se llama directamente a `restartWizard()` sin enviar nada al backend.

---

### 3. Detección de intención via LLM (backend)

**Archivo:** `DataBase/api/services/chat_service.py` — `call_qa_llm()`

Se agrega al system prompt del modo QA la siguiente instrucción (criterio conservador):

> "Si el usuario expresa de forma **clara e inequívoca** que quiere ver un volumen diferente, otra imagen, otro corte, u otra resonancia, incluye el marcador `[RESTART_WIZARD]` al final de tu respuesta. Si hay cualquier ambigüedad o duda, responde con normalidad sin incluir el marcador."

Después de obtener la respuesta del LLM:
- Se detecta si el texto contiene `[RESTART_WIZARD]`
- Si sí: se elimina el marcador con `text.replace('[RESTART_WIZARD]', '').strip()` y se retorna `restart_wizard=True`
- Si no: `restart_wizard=False`

**Archivo:** `DataBase/api/routes/chat.py`

La respuesta JSON incluye el nuevo campo:
```json
{
  "message": "...",
  "options": [],
  "resolved_params": { "class": "ms", "modality": "T2", "noise": "3", "rf": "20" },
  "volume_id": "ms_t2_pn3_rf20",
  "restart_wizard": false
}
```

---

### 4. `restartWizard()` — reinicio con historial conservado

**Archivo:** `frontend/src/useChatStore.js`

Nueva función que reemplaza a `reset()` para este flujo:

```js
const restartWizard = useCallback(() => {
  if (inflightRef.current) return;
  consecutiveErrors.current = 0;
  // NO se borra messages — historial conservado
  setResolvedParams(EMPTY_PARAMS);
  setCurrentOptions([]);
  setHasPendingQuestion(false);
  setWizardComplete(false);
  _callBackend(messages, EMPTY_PARAMS); // pasa historial, parámetros vacíos
}, [_callBackend, messages]);
```

El backend recibe el historial existente con `resolved_params` vacíos → el wizard detecta que no hay parámetros y arranca la primera pregunta (clase/condición del cerebro), visible debajo del historial anterior.

**Disparadores de `restartWizard()`:**
1. Clic en botón "Ver otro volumen" del segundo mensaje
2. `_applyResponse()` detecta `data.restart_wizard === true` en respuesta del modo QA

---

### 5. Contrato de API — cambio mínimo

| Campo | Tipo | Presente en | Descripción |
|-------|------|-------------|-------------|
| `restart_wizard` | `boolean` | Respuestas del modo QA | `true` solo cuando el LLM detecta intención inequívoca de ver otro volumen |

El payload enviado al backend no cambia.

---

## Flujo completo

```
Usuario responde las 4 preguntas del wizard
        ↓
Backend retorna volume_id
        ↓
Frontend: mensaje ✅ inmediato
        ↓ (800ms)
Frontend: segundo mensaje local con botón "Ver otro volumen"
        ↓
        ├─ Usuario hace clic en "Ver otro volumen"
        │       → restartWizard() directo
        │
        └─ Usuario escribe texto libre en modo QA
                ↓
           Backend QA responde
                ├─ restart_wizard: true  → restartWizard()
                └─ restart_wizard: false → mensaje normal
```

---

## Criterios de aceptación

1. Después de cada carga exitosa de volumen, aparece un segundo mensaje del asistente ~800ms después del mensaje de éxito.
2. El segundo mensaje contiene el botón "Ver otro volumen".
3. Al hacer clic en "Ver otro volumen", el wizard reinicia y hace la primera pregunta, con el historial anterior visible arriba.
4. Al escribir texto libre con intención clara de ver otro volumen (ej. "quiero ver otra imagen"), el LLM detecta la intención y reinicia el wizard automáticamente.
5. Frases ambiguas (ej. "¿qué diferencia hay entre T1 y T2?") no disparan el reinicio.
6. El historial de mensajes se conserva en todos los casos de reinicio.
