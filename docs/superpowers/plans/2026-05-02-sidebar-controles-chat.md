# Sidebar: Controles arriba, Chat abajo, 50/50 — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reorganizar el panel lateral izquierdo para que Controles quede arriba del Chat, ambos compartan el espacio en 50/50 con `flex: 1`, y ambos estén expandidos por defecto.

**Architecture:** Un solo archivo afectado (`MainViewer.jsx`). Se eliminan el estado y los efectos del hint de Controles (código dead una vez que los controles están expandidos por defecto), se reestructura el JSX del `aside` para invertir el orden de los dos slots y darles `flex: 1` simétrico, y se ajusta el acordeón de Controles para trabajar con altura flexible en lugar de `maxHeight` fijo.

**Tech Stack:** React 18, inline styles (patrón existente).

---

## Mapa de archivos

| Archivo | Acción |
|---|---|
| `frontend/src/MainViewer.jsx` | Modificar — único archivo afectado |

---

### Task 1: Eliminar hint de Controles y cambiar estado inicial

**Files:**
- Modify: `frontend/src/MainViewer.jsx`

- [ ] **Step 1: Leer el archivo para ubicar las líneas exactas**

```bash
grep -n "controlsHint\|controlsExpanded\|CONTROLS_BODY_MAX_CSS" \
  "/home/stivenson/projects/Semillero DSI/project-MRI/frontend/src/MainViewer.jsx"
```

- [ ] **Step 2: Cambiar `controlsExpanded` a `true` por defecto**

Ubicar la línea:
```js
const [controlsExpanded, setControlsExpanded] = useState(false);
```
Reemplazarla por:
```js
const [controlsExpanded, setControlsExpanded] = useState(true);
```

- [ ] **Step 3: Eliminar las dos líneas de estado del hint**

Eliminar estas dos líneas del bloque de `useState`:
```js
const [controlsHintDismissed, setControlsHintDismissed] = useState(false);
const [controlsHintReady, setControlsHintReady] = useState(false);
```

- [ ] **Step 4: Eliminar los dos `useEffect` del hint**

Eliminar el primer bloque (buscar `controlsHintDismissed` en los deps):
```js
useEffect(() => {
  if (controlsHintDismissed) {
    setControlsHintReady(false);
    return;
  }
  if (controlsExpanded) {
    setControlsHintReady(false);
    return;
  }
  const t = setTimeout(() => setControlsHintReady(true), 1400);
  return () => clearTimeout(t);
}, [controlsExpanded, controlsHintDismissed]);
```

Eliminar el segundo bloque (buscar `controlsHintReady` en los deps):
```js
useEffect(() => {
  if (!controlsHintReady || controlsHintDismissed) return;
  const t = setTimeout(() => setControlsHintDismissed(true), 12000);
  return () => clearTimeout(t);
}, [controlsHintReady, controlsHintDismissed]);
```

- [ ] **Step 5: Limpiar `toggleControlsAccordion` — quitar referencia a `setControlsHintDismissed`**

Ubicar la función:
```js
const toggleControlsAccordion = () => {
  setControlsExpanded((prev) => {
    if (!prev) setControlsHintDismissed(true);
    return !prev;
  });
};
```
Reemplazarla por:
```js
const toggleControlsAccordion = () => {
  setControlsExpanded((prev) => !prev);
};
```

- [ ] **Step 6: Eliminar la constante `CONTROLS_BODY_MAX_CSS`**

Eliminar la línea:
```js
const CONTROLS_BODY_MAX_CSS = "min(70vh, 720px)";
```
(Ya no se usará — el acordeón pasa a usar `flex: 1` en Task 2.)

- [ ] **Step 7: Verificar que el proyecto compila**

```bash
cd "/home/stivenson/projects/Semillero DSI/project-MRI/frontend"
node node_modules/vite/bin/vite.js build 2>&1 | tail -10
```
Esperado: `✓ built in ...` sin errores.

- [ ] **Step 8: Commit**

```bash
cd "/home/stivenson/projects/Semillero DSI/project-MRI"
git add frontend/src/MainViewer.jsx
git commit -m "refactor(sidebar): eliminar hint controles, expandir por defecto"
```

---

### Task 2: Reestructurar el JSX del aside — invertir orden y ajustar acordeón

**Files:**
- Modify: `frontend/src/MainViewer.jsx`

- [ ] **Step 1: Leer el bloque del `aside` completo**

Leer desde la línea donde empieza `<aside` hasta `</aside>` para tener el contexto exacto antes de editar.

- [ ] **Step 2: Eliminar el tooltip JSX del hint de Controles y la animación CSS**

Dentro del bloque `<style>` del JSX, eliminar:
```css
@keyframes controlsHintDropIn {
  from { opacity: 0; transform: translate(-50%, -10px); }
  to { opacity: 1; transform: translate(-50%, 0); }
}
```

En el JSX del aside, eliminar el bloque condicional completo del tooltip:
```jsx
{controlsHintReady && !controlsHintDismissed && !controlsExpanded && (
  <div role="status" aria-live="polite" style={{ position: "absolute", ... }}>
    ...
  </div>
)}
```

- [ ] **Step 3: Reemplazar el contenido completo del `aside`**

El `aside` actual tiene este orden:
1. `div.sidebar-chat-slot` (Chat)
2. `div` de Controles (al fondo)

Reemplazar el contenido interior del `<aside>` (entre `>` y `</aside>`) con el siguiente JSX, que invierte el orden y da `flex: 1` a ambos slots:

```jsx
{/* ── Controles (arriba, flex: 1) ───────────────────── */}
<div
  style={{
    flex: 1,
    minHeight: 0,
    display: "flex",
    flexDirection: "column",
    borderBottom: "1px solid #1f6feb44",
    background: "#0d1117",
    overflow: "hidden",
    position: "relative",
    zIndex: 3,
  }}
>
  <div
    role="button"
    tabIndex={0}
    aria-expanded={controlsExpanded}
    onClick={(e) => { e.preventDefault(); toggleControlsAccordion(); }}
    onKeyDown={onControlsHeaderKeyDown}
    style={{
      padding: "12px 14px",
      display: "flex",
      alignItems: "center",
      justifyContent: "space-between",
      cursor: "pointer",
      userSelect: "none",
      flexShrink: 0,
      background: controlsExpanded
        ? "linear-gradient(90deg, #1f6feb18 0%, transparent 100%)"
        : "transparent",
      transition: "background 0.2s",
    }}
  >
    <span style={{ fontSize: 12, fontWeight: 700, color: "#4fc3f7", textTransform: "uppercase", letterSpacing: "0.08em" }}>⚙ Controles</span>
    <span aria-hidden style={{ color: "#4fc3f7", fontSize: 11 }}>{controlsExpanded ? "▲" : "▼"}</span>
  </div>

  <div
    style={{
      flex: 1,
      minHeight: 0,
      overflow: "hidden",
      maxHeight: controlsExpanded ? "100%" : 0,
      transition: "max-height 0.32s ease",
    }}
  >
    <div
      style={{
        padding: "4px 14px 16px",
        display: "flex",
        flexDirection: "column",
        gap: 14,
        overflowY: "auto",
        height: "100%",
        boxSizing: "border-box",
        borderTop: controlsExpanded ? "1px solid #21262d" : "none",
      }}
    >
      {filterSections}
    </div>
  </div>
</div>

{/* ── Chat (abajo, flex: 1) ───────────────────────────── */}
<div
  className="sidebar-chat-slot"
  style={{
    flex: 1,
    minHeight: 0,
    minWidth: 0,
    padding: "12px 12px 8px",
    display: "flex",
    flexDirection: "column",
    overflow: "hidden",
    borderTop: "1px solid #2a2a2a",
  }}
>
  <ChatPanel
    variant="embedded"
    isOpen
    messages={chat.messages}
    currentOptions={chat.currentOptions}
    isLoading={chat.isLoading}
    onSendMessage={chat.sendMessage}
    onSelectOption={chat.selectOption}
    onReset={chat.reset}
    onClose={chat.close}
  />
</div>
```

- [ ] **Step 4: Verificar que el proyecto compila sin errores**

```bash
cd "/home/stivenson/projects/Semillero DSI/project-MRI/frontend"
node node_modules/vite/bin/vite.js build 2>&1 | tail -10
```
Esperado: `✓ built in ...` sin errores ni warnings nuevos.

- [ ] **Step 5: Buscar referencias huérfanas a variables eliminadas**

```bash
grep -n "controlsHintDismissed\|controlsHintReady\|CONTROLS_BODY_MAX_CSS" \
  "/home/stivenson/projects/Semillero DSI/project-MRI/frontend/src/MainViewer.jsx"
```
Esperado: sin resultados. Si aparece alguno, eliminarlo.

- [ ] **Step 6: Commit**

```bash
cd "/home/stivenson/projects/Semillero DSI/project-MRI"
git add frontend/src/MainViewer.jsx
git commit -m "feat(sidebar): controles arriba del chat, 50/50 flex, expandidos por defecto"
```
