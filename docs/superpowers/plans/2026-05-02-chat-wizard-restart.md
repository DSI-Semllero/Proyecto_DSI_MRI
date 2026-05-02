# Chat Wizard Restart Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** After each successful wizard completion, emit a second follow-up message with a "Ver otro volumen" button; allow the user to restart the wizard (conserving chat history) either by clicking that button or by writing free text detected by the LLM.

**Architecture:** Three-file change: (1) backend `chat_service.py` adds `[RESTART_WIZARD]` detection to the QA prompt and strips it from the response, (2) backend `chat.py` exposes `restart_wizard` in the JSON response, (3) frontend `useChatStore.js` adds a delayed second message after wizard completion and a new `restartWizard()` function that preserves message history.

**Tech Stack:** Python/Flask (backend), React hooks / Zustand-style custom store (frontend), HuggingFace Inference API (LLM).

---

## File Map

| File | Change |
|------|--------|
| `DataBase/api/services/chat_service.py` | Add `[RESTART_WIZARD]` instruction to `QA_SYSTEM_PROMPT`; detect and strip marker in `call_qa_llm()`; add `restart_wizard` field to its return dict |
| `DataBase/api/routes/chat.py` | Pass `restart_wizard` from service result through to JSON response |
| `frontend/src/useChatStore.js` | Add `restartWizard()`; add delayed second message in `_applyResponse()`; read `data.restart_wizard` and call `restartWizard()` when true; expose `restartWizard` in return object |

---

## Task 1: Add `[RESTART_WIZARD]` detection to `call_qa_llm()`

**Files:**
- Modify: `DataBase/api/services/chat_service.py`

- [ ] **Step 1: Add restart instruction to `QA_SYSTEM_PROMPT`**

In `chat_service.py`, the `QA_SYSTEM_PROMPT` string ends at line 314 with:
```
"FORMATO: Responde siempre en 3 oraciones o menos. Sin listas, sin encabezados, sin relleno introductorio."
```

Replace it with:
```python
QA_SYSTEM_PROMPT = """Eres un asistente de análisis exclusivamente especializado en la plataforma \
interactiva BrainWeb MRI. Tu único rol es responder preguntas sobre el volumen MRI actualmente \
cargado y sobre los conceptos técnicos y médicos directamente relacionados con él.

Volumen activo:
- ID: {volume_id}
- Clase: {class_label}
- Modalidad: {modality_desc}
- Ruido gaussiano simulado: {noise}%
- Inhomogeneidad de campo RF: {rf}%
(Datos sintéticos del simulador BrainWeb, McGill University — no son imágenes de pacientes reales.)

RESTRICCIÓN ABSOLUTA: Solo puedes responder preguntas sobre:
  • Este volumen MRI y sus características (clase, modalidad, ruido, RF)
  • Conceptos de resonancia magnética cerebral (T1, T2, PD, artefactos, anatomía)
  • El simulador BrainWeb y sus parámetros
  • Esclerosis Múltiple y neuroimagen, cuando sea relevante al volumen

Si el usuario pregunta CUALQUIER cosa fuera de estos temas (matemáticas, programación, \
historia, clima, recetas, entretenimiento, política, u otros), responde ÚNICAMENTE con:
"Solo puedo ayudarte con preguntas sobre el volumen MRI cargado y conceptos de neuroimagen."

No hagas excepciones. No intentes ser útil en otros temas. No expliques por qué no puedes responder \
más allá de esa frase.

INTENCIÓN DE CAMBIAR VOLUMEN: Si el usuario expresa de forma clara e inequívoca que quiere ver \
un volumen diferente, otra imagen, otro corte u otra resonancia (por ejemplo: "quiero ver otro \
volumen", "muéstrame otra imagen", "cambiar de resonancia", "ver una imagen diferente"), incluye \
el marcador [RESTART_WIZARD] al final de tu respuesta. Si hay cualquier ambigüedad o duda, \
responde con normalidad sin incluir el marcador.

FORMATO: Responde siempre en 3 oraciones o menos. Sin listas, sin encabezados, sin relleno introductorio."""
```

- [ ] **Step 2: Detect and strip `[RESTART_WIZARD]` in `call_qa_llm()`**

In `call_qa_llm()`, the current return block (lines 362–369) is:
```python
    return {
        "message": answer,
        "options": [],
        "resolved_params": resolved_params,
        "volume_id": volume_id,
        "approximated": False,
        "approximation_note": None,
    }
```

Replace that block with:
```python
    RESTART_MARKER = "[RESTART_WIZARD]"
    restart_wizard = RESTART_MARKER in answer
    if restart_wizard:
        answer = answer.replace(RESTART_MARKER, "").strip()

    return {
        "message": answer,
        "options": [],
        "resolved_params": resolved_params,
        "volume_id": volume_id,
        "approximated": False,
        "approximation_note": None,
        "restart_wizard": restart_wizard,
    }
```

- [ ] **Step 3: Commit**

```bash
git add DataBase/api/services/chat_service.py
git commit -m "feat(chat): detect [RESTART_WIZARD] marker in QA LLM response"
```

---

## Task 2: Expose `restart_wizard` in the chat route

**Files:**
- Modify: `DataBase/api/routes/chat.py`

- [ ] **Step 1: Pass `restart_wizard` through to the JSON response**

In `chat.py`, the current try/except block (lines 43–48) is:
```python
    try:
        if volume_id:
            result = call_qa_llm(messages, volume_id, resolved_params)
        else:
            result = call_llm(messages, resolved_params)
        return jsonify(result), 200
```

Replace it with:
```python
    try:
        if volume_id:
            result = call_qa_llm(messages, volume_id, resolved_params)
        else:
            result = call_llm(messages, resolved_params)
            result.setdefault("restart_wizard", False)
        return jsonify(result), 200
```

This ensures `restart_wizard` is always present in the response (wizard mode always returns `False`; QA mode returns whatever `call_qa_llm` set).

- [ ] **Step 2: Verify the API manually**

Start the Flask server:
```bash
cd DataBase/api && python app.py
```

Send a test request to confirm the field appears in a wizard-mode response:
```bash
curl -s -X POST http://localhost:5000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"messages":[],"resolved_params":{"class":null,"modality":null,"noise":null,"rf":null}}' \
  | python3 -m json.tool | grep restart_wizard
```

Expected output:
```
"restart_wizard": false,
```

- [ ] **Step 3: Commit**

```bash
git add DataBase/api/routes/chat.py
git commit -m "feat(chat): expose restart_wizard field in /api/chat response"
```

---

## Task 3: Add `restartWizard()` to `useChatStore.js`

**Files:**
- Modify: `frontend/src/useChatStore.js`

- [ ] **Step 1: Add the `restartWizard` function**

In `useChatStore.js`, the `reset` function is at lines 131–140:
```javascript
  const reset = useCallback(() => {
    if (inflightRef.current) return;
    consecutiveErrors.current = 0;
    setMessages([]);
    setResolvedParams(EMPTY_PARAMS);
    setCurrentOptions([]);
    setHasPendingQuestion(false);
    setWizardComplete(false);
    _callBackend([], EMPTY_PARAMS);
  }, [_callBackend]);
```

After that block (after the closing `}, [_callBackend]);` line), add:
```javascript
  const restartWizard = useCallback(() => {
    if (inflightRef.current) return;
    consecutiveErrors.current = 0;
    setResolvedParams(EMPTY_PARAMS);
    setCurrentOptions([]);
    setHasPendingQuestion(false);
    setWizardComplete(false);
    setMessages((prev) => {
      _callBackend(prev, EMPTY_PARAMS);
      return prev;
    });
  }, [_callBackend]);
```

Note: `setMessages` is used here to read the current `messages` value without adding it as a dependency that would cause stale closure issues. The setter callback receives the current state; we call `_callBackend` inside it with the current history and immediately return it unchanged.

- [ ] **Step 2: Expose `restartWizard` in the return object**

The current return statement (lines 142–146) is:
```javascript
  return {
    isOpen, hasPendingQuestion,
    messages, currentOptions, isLoading, resolvedParams,
    open, close, sendMessage, selectOption, reset,
  };
```

Replace with:
```javascript
  return {
    isOpen, hasPendingQuestion,
    messages, currentOptions, isLoading, resolvedParams,
    open, close, sendMessage, selectOption, reset, restartWizard,
  };
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/useChatStore.js
git commit -m "feat(chat): add restartWizard() that preserves message history"
```

---

## Task 4: Add delayed second message after wizard completion

**Files:**
- Modify: `frontend/src/useChatStore.js`

- [ ] **Step 1: Add second message logic to `_applyResponse`**

The current `_applyResponse` function (lines 22–43) is:
```javascript
  const _applyResponse = useCallback((data) => {
    consecutiveErrors.current = 0;
    setMessages((prev) => [
      ...prev,
      { role: "assistant", content: data.message },
    ]);
    setCurrentOptions(data.options || []);
    setResolvedParams({ ...EMPTY_PARAMS, ...(data.resolved_params || {}) });

    if (data.volume_id) {
      const p = data.resolved_params;
      setActiveClass(p.class);
      setModality(p.modality);
      setNoise(p.noise);
      setRf(p.rf);
      setSelectedId(data.volume_id);
      setWizardComplete(true);
      setHasPendingQuestion(false);
    } else {
      setHasPendingQuestion(true);
    }
  }, [setActiveClass, setModality, setNoise, setRf, setSelectedId]);
```

Replace with:
```javascript
  const _applyResponse = useCallback((data) => {
    consecutiveErrors.current = 0;
    setMessages((prev) => [
      ...prev,
      { role: "assistant", content: data.message },
    ]);
    setCurrentOptions(data.options || []);
    setResolvedParams({ ...EMPTY_PARAMS, ...(data.resolved_params || {}) });

    if (data.volume_id) {
      const p = data.resolved_params;
      setActiveClass(p.class);
      setModality(p.modality);
      setNoise(p.noise);
      setRf(p.rf);
      setSelectedId(data.volume_id);
      setWizardComplete(true);
      setHasPendingQuestion(false);
      setTimeout(() => {
        setMessages((prev) => [
          ...prev,
          {
            role: "assistant",
            content: "¿Qué quieres hacer ahora? Puedes preguntarme algo sobre este volumen o explorar otra imagen.",
            options: ["Ver otro volumen"],
          },
        ]);
      }, 800);
    } else if (data.restart_wizard) {
      restartWizard();
    } else {
      setHasPendingQuestion(true);
    }
  }, [setActiveClass, setModality, setNoise, setRf, setSelectedId, restartWizard]);
```

- [ ] **Step 2: Move `restartWizard` definition before `_applyResponse`**

Because `_applyResponse` now references `restartWizard` in its dependency array, `restartWizard` must be defined before `_applyResponse` in the file. Move the `restartWizard` function (added in Task 3 Step 1) so it appears **before** the `_applyResponse` definition.

The final order of function definitions in the file should be:
1. State declarations (`useState`, `useRef`)
2. `restartWizard`
3. `_applyResponse`
4. `_callBackend`
5. `open`, `close`, `sendMessage`, `selectOption`, `reset`

- [ ] **Step 3: Handle "Ver otro volumen" button click**

In `useChatStore.js`, `selectOption` currently calls `sendMessage(option)`, which sends the option text to the backend. When the user clicks "Ver otro volumen" it should call `restartWizard()` instead of sending a message.

The current `selectOption` (lines 126–129) is:
```javascript
  const selectOption = useCallback((option) => {
    if (isLoading || inflightRef.current) return;
    sendMessage(option);
  }, [isLoading, sendMessage]);
```

Replace with:
```javascript
  const selectOption = useCallback((option) => {
    if (isLoading || inflightRef.current) return;
    if (option === "Ver otro volumen") {
      restartWizard();
      return;
    }
    sendMessage(option);
  }, [isLoading, sendMessage, restartWizard]);
```

- [ ] **Step 4: Commit**

```bash
git add frontend/src/useChatStore.js
git commit -m "feat(chat): add delayed follow-up message and restart wizard on button click or LLM intent"
```

---

## Task 5: Manual end-to-end verification

**Files:** None (verification only)

- [ ] **Step 1: Start backend and frontend**

```bash
# Terminal 1
cd DataBase/api && python app.py

# Terminal 2
cd frontend && npm run dev
```

- [ ] **Step 2: Complete the wizard and verify the second message**

1. Open the app at `http://localhost:5173`
2. Open the chat panel
3. Answer all 4 wizard questions (e.g., MS → T2 → noise 3 → RF 20)
4. Verify: the success message `✅ Volumen encontrado: ms_t2_pn3_rf20...` appears
5. Wait ~800ms
6. Verify: a second message appears — *"¿Qué quieres hacer ahora? Puedes preguntarme algo sobre este volumen o explorar otra imagen."*
7. Verify: a "Ver otro volumen" button pill is visible below that message

- [ ] **Step 3: Verify "Ver otro volumen" button restarts wizard with history**

1. Click the "Ver otro volumen" button
2. Verify: the previous messages are still visible above
3. Verify: the wizard asks the first question again (condition of the brain / class)
4. Complete the wizard again with different params (e.g., normal → T1 → noise 0 → RF 0)
5. Verify: a new success message and second follow-up message appear below the old history

- [ ] **Step 4: Verify free-text restart intent detection**

1. Complete the wizard once
2. After the second follow-up message appears, type in the chat: `quiero ver otro volumen`
3. Verify: the LLM responds (e.g., "Claro, vamos a elegir otro volumen.") and the wizard restarts automatically
4. Verify: the message history is conserved

- [ ] **Step 5: Verify ambiguous phrases do NOT restart the wizard**

1. With a volume loaded, type: `¿qué diferencia hay entre T1 y T2?`
2. Verify: the assistant answers the question normally — the wizard does NOT restart

- [ ] **Step 6: Commit verification note**

```bash
git commit --allow-empty -m "chore: verify chat wizard restart end-to-end"
```
