# Sidebar: Controles arriba, Chat abajo, 50/50 — Diseño

**Fecha:** 2026-05-02  
**Archivos afectados:** `frontend/src/MainViewer.jsx`, `frontend/src/ChatPanel.jsx`

## Objetivo

Reorganizar el panel lateral izquierdo para que:
1. Los Controles queden **arriba** del Chat (orden invertido respecto al estado actual).
2. Ambos secciones compartan el espacio vertical del aside en **50% / 50%** usando `flex: 1`.
3. Ambos queden **expandidos por defecto**.
4. El Chat siga teniendo opción de minimizarse (comportamiento existente de `embeddedMinimized`).
5. Los Controles sigan teniendo opción de colapsar/expandir con el botón toggle.

## Estructura actual vs. objetivo

```
ACTUAL                         OBJETIVO
─────────────────────────      ─────────────────────────
aside (flex column)            aside (flex column)
  └─ sidebar-chat-slot         └─ controls-slot          ← NUEVO (flex: 1)
       (flex: 1)                    └─ header toggle
  └─ Controles                      └─ cuerpo filtros
       (flexShrink: 0)         └─ sidebar-chat-slot      ← MOVIDO (flex: 1)
       al fondo                     └─ ChatPanel
```

## Cambios detallados

### MainViewer.jsx

**1. Estado inicial de `controlsExpanded`**

```js
// Antes:
const [controlsExpanded, setControlsExpanded] = useState(false);
// Después:
const [controlsExpanded, setControlsExpanded] = useState(true);
```

**2. Eliminar estado de hints de Controles**

Eliminar las dos líneas de estado:
```js
const [controlsHintDismissed, setControlsHintDismissed] = useState(false);
const [controlsHintReady, setControlsHintReady] = useState(false);
```

**3. Eliminar los dos useEffect de hints de Controles**

- El efecto que activa `controlsHintReady` (deps: `[controlsExpanded, controlsHintDismissed]`).
- El efecto que auto-descarta el hint tras 12 s (deps: `[controlsHintReady, controlsHintDismissed]`).

**4. Eliminar el tooltip JSX del hint de Controles**

El bloque `{controlsHintReady && !controlsHintDismissed && !controlsExpanded && ( ... )}` y la animación CSS `@keyframes controlsHintDropIn`.

**5. Mover el bloque de Controles encima de `sidebar-chat-slot`**

El aside actualmente tiene este orden en el JSX:
```
sidebar-chat-slot   ← Chat
div Controles       ← controles accordion (abajo)
```
Debe quedar:
```
div controls-slot   ← controles accordion (arriba)
sidebar-chat-slot   ← Chat
```

**6. Nuevo contenedor `controls-slot`**

El bloque de Controles (header + cuerpo) se envuelve en un `div` con:
```js
style={{
  flex: 1,
  minHeight: 0,
  display: "flex",
  flexDirection: "column",
  borderBottom: "1px solid #1f6feb44",
  background: "#0d1117",
  overflow: "hidden",
}}
```

El cuerpo interior del acordeón (el div con `maxHeight` animado) pasa a usar:
```js
style={{
  flex: 1,
  minHeight: 0,
  overflow: "hidden",
  maxHeight: controlsExpanded ? "100%" : 0,
  transition: "max-height 0.32s ease",
}}
```

Y el div interior con los filtros:
```js
style={{
  padding: "0 14px 16px",
  paddingTop: 4,
  display: "flex",
  flexDirection: "column",
  gap: 14,
  overflowY: "auto",
  height: "100%",
  boxSizing: "border-box",
  borderTop: controlsExpanded ? "1px solid #21262d" : "none",
}}
```

**7. `sidebar-chat-slot` mantiene `flex: 1, minHeight: 0`**

Ya lo tiene — sin cambio estructural, solo confirmar que sigue con esos valores.

**8. Flecha del toggle de Controles**

Actualizar la flecha: cuando expandido muestra `▲`, cuando colapsado muestra `▼` (antes era `▼` / `◀`).

### ChatPanel.jsx

**9. Sin cambios necesarios**

`embeddedMinimized` ya inicializa en `false` — el chat ya empieza expandido. El botón de minimizar sigue funcionando igual.

## Lo que NO cambia

- Lógica de `toggleControlsAccordion` y `onControlsHeaderKeyDown`.
- Comportamiento del Chat (minimizar/expandir con el botón `×` / botón "Expandir asistente MRI").
- Responsive CSS existente (`.filters-aside`, `.sidebar-chat-slot`, media queries).
- Todo el resto de `MainViewer`: canvas 3D, paneles inferiores, filtros, footer.
