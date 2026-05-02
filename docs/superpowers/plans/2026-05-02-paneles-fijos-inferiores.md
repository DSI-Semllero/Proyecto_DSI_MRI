# Paneles Fijos Inferiores — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reemplazar los 3 paneles inferiores colapsables (Axial/Sagital/Coronal) en `MainViewer.jsx` por paneles fijos siempre visibles con imagen del corte y slider.

**Architecture:** Se elimina la capa flotante (`FloatingSlicePanel`, `BottomAxisHeader`, toda la lógica de toggle/animaciones) y se introduce un componente inline `BottomSlicePanel` que vive directamente en la franja inferior. El canvas 3D ocupa `flex: 1` y los paneles inferiores tienen altura fija de ~200px.

**Tech Stack:** React 18, Vite, inline styles (patrón existente del proyecto).

---

## Mapa de archivos

| Archivo | Acción |
|---|---|
| `frontend/src/MainViewer.jsx` | Modificar — único archivo afectado |

---

### Task 1: Eliminar componentes y estado obsoleto

**Files:**
- Modify: `frontend/src/MainViewer.jsx`

- [ ] **Step 1: Eliminar los componentes `BottomAxisHeader` y `FloatingSlicePanel`**

Borrar completamente las funciones `BottomAxisHeader` (líneas 90–133) y `FloatingSlicePanel` (líneas 136–223) del archivo. No tocar nada más.

- [ ] **Step 2: Eliminar las constantes y estado relacionados con los paneles colapsables**

En el cuerpo de `MainViewer`, eliminar:

```js
// Eliminar esta constante al inicio del archivo (fuera del componente):
const INITIAL_PANEL_EXPANDED = { axial: true, sagital: true, coronal: true };

// Eliminar estas líneas de useState dentro de MainViewer:
const [panelExpanded, setPanelExpanded] = useState(INITIAL_PANEL_EXPANDED);
const [panelClosing, setPanelClosing]   = useState({ axial: false, sagital: false, coronal: false });
const [sliceHintDismissed, setSliceHintDismissed] = useState(false);
const [sliceHintReady, setSliceHintReady] = useState(false);
```

- [ ] **Step 3: Eliminar las funciones `togglePanelExpanded` y `closePanelExpanded`**

```js
// Eliminar estas funciones:
const togglePanelExpanded = (axis) => { ... };
const closePanelExpanded  = (axis) => { ... };
```

- [ ] **Step 4: Eliminar los efectos relacionados con paneles y hint de cortes**

Eliminar los siguientes bloques `useEffect`:

1. El efecto de colapso automático 2 s post-carga (buscar `scheduleCollapse`).
2. El efecto que establece `sliceHintDismissed(false)` al cambiar `selectedId`.
3. El efecto que controla `sliceHintReady` según `allCollapsed`.
4. El efecto que auto-descarta el hint tras 12 s (`sliceHintReady, sliceHintDismissed`).

- [ ] **Step 5: Eliminar las animaciones CSS de paneles flotantes**

Dentro del bloque `<style>` del JSX, eliminar las reglas:

```css
@keyframes slicePanelFloatIn { ... }
@keyframes slicePanelFloatOut { ... }
.slice-panel-closing { ... }
```

- [ ] **Step 6: Eliminar la capa flotante `slice-float-layer` del JSX**

Dentro de `canvas-stack`, eliminar completamente el bloque:

```jsx
{selectedId && (
  <div className="slice-float-layer" ...>
    {AXIS_CONFIG.map(...FloatingSlicePanel...)}
  </div>
)}
```

- [ ] **Step 7: Eliminar el tooltip de cortes del JSX**

Dentro de la `div` con `position: relative` encima de `bottom-panels`, eliminar el bloque condicional `{selectedId && sliceHintReady && !sliceHintDismissed && ( ... )}` completo.

- [ ] **Step 8: Verificar que el proyecto compila sin errores**

```bash
cd "/home/stivenson/projects/Semillero DSI/project-MRI/frontend"
npm run build 2>&1 | tail -20
```

Esperado: sin errores de compilación (puede haber warnings de variables no usadas — los resolvemos en el siguiente step).

- [ ] **Step 9: Eliminar imports y variables que quedaron sin uso**

Revisar si `CONTROLS_BODY_MAX_CSS` sigue siendo necesaria (sí, la usa el acordeón de Controles — mantener). Confirmar que no quedaron referencias a `panelExpanded`, `panelClosing`, `sliceHintReady`, `sliceHintDismissed`, `togglePanelExpanded`, `closePanelExpanded`.

- [ ] **Step 10: Commit**

```bash
cd "/home/stivenson/projects/Semillero DSI/project-MRI"
git add frontend/src/MainViewer.jsx
git commit -m "refactor(viewer): eliminar paneles flotantes y lógica de toggle"
```

---

### Task 2: Crear el componente `BottomSlicePanel`

**Files:**
- Modify: `frontend/src/MainViewer.jsx`

- [ ] **Step 1: Agregar el componente `BottomSlicePanel` antes de `MainViewer`**

Insertar el siguiente componente en `MainViewer.jsx`, justo antes de la función `export default function MainViewer()`:

```jsx
function BottomSlicePanel({ volumeId, axis, label, color, index, texIndex, onSliderChange }) {
  const [displaySrc, setDisplaySrc] = useState(null);
  const [loading, setLoading] = useState(true);

  const targetSrc = `${API}/volumes/${volumeId}/slice?axis=${axis}&index=${texIndex}`;

  useEffect(() => {
    setDisplaySrc(null);
    setLoading(true);
  }, [volumeId, axis]);

  useEffect(() => {
    const img = new Image();
    img.onload = () => {
      setDisplaySrc(targetSrc);
      setLoading(false);
    };
    img.src = targetSrc;
    return () => { img.onload = null; };
  }, [targetSrc]);

  return (
    <div
      style={{
        flex: 1,
        minWidth: 0,
        display: "flex",
        flexDirection: "column",
        background: "#161b22",
        border: `1px solid ${color}66`,
        borderRadius: 8,
        overflow: "hidden",
      }}
    >
      {/* Cabecera */}
      <div
        style={{
          padding: "4px 10px",
          borderBottom: "1px solid #21262d",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          flexShrink: 0,
          background: "#161b22",
        }}
      >
        <span
          style={{
            fontSize: 11,
            fontWeight: 700,
            color,
            textTransform: "uppercase",
            letterSpacing: "0.06em",
          }}
        >
          {label}
        </span>
        <span
          style={{
            background: "#0d0d0d",
            borderRadius: 4,
            padding: "1px 6px",
            fontSize: 11,
            color: "#ccc",
            fontFamily: "monospace",
          }}
        >
          {index}
        </span>
      </div>

      {/* Imagen */}
      <div
        style={{
          flex: 1,
          background: "#000",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          position: "relative",
          overflow: "hidden",
          minHeight: 0,
        }}
      >
        {loading && (
          <div
            style={{
              width: 20,
              height: 20,
              border: "3px solid #21262d",
              borderTop: `3px solid ${color}`,
              borderRadius: "50%",
              animation: "spin 0.8s linear infinite",
            }}
          />
        )}
        {displaySrc && (
          <img
            src={displaySrc}
            alt={axis}
            style={{
              width: "100%",
              height: "100%",
              objectFit: "contain",
              display: "block",
            }}
          />
        )}
      </div>

      {/* Slider */}
      <div
        style={{
          padding: "5px 10px",
          borderTop: "1px solid #21262d",
          background: "#0d1117",
          flexShrink: 0,
        }}
      >
        <input
          type="range"
          min={0}
          max={180}
          value={index}
          onChange={(e) => onSliderChange(Number(e.target.value))}
          style={{ width: "100%", accentColor: color, cursor: "pointer" }}
        />
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Verificar que el proyecto compila**

```bash
cd "/home/stivenson/projects/Semillero DSI/project-MRI/frontend"
npm run build 2>&1 | tail -20
```

Esperado: sin errores.

- [ ] **Step 3: Commit**

```bash
cd "/home/stivenson/projects/Semillero DSI/project-MRI"
git add frontend/src/MainViewer.jsx
git commit -m "feat(viewer): agregar componente BottomSlicePanel fijo"
```

---

### Task 3: Reemplazar la franja inferior con los 3 paneles fijos

**Files:**
- Modify: `frontend/src/MainViewer.jsx`

- [ ] **Step 1: Ajustar la altura de la franja inferior**

Localizar el div con className `"bottom-panels"`. Reemplazar su `style` actual por:

```jsx
<div
  className="bottom-panels"
  style={{
    display: "flex",
    alignItems: "stretch",
    gap: 10,
    padding: "8px 14px",
    borderTop: "1px solid #2a2a2a",
    flexShrink: 0,
    boxSizing: "border-box",
    width: "100%",
    height: 200,          // altura fija
  }}
>
```

- [ ] **Step 2: Reemplazar el contenido de `bottom-panels` con los 3 `BottomSlicePanel`**

Reemplazar el contenido interior del div `bottom-panels`:

```jsx
{selectedId ? (
  AXIS_CONFIG.map(({ axis, label, color }) => (
    <BottomSlicePanel
      key={axis}
      volumeId={selectedId}
      axis={axis}
      label={label}
      color={color}
      index={indices[axis]}
      texIndex={texIndices[axis]}
      onSliderChange={(val) => handleSlider(axis, val)}
    />
  ))
) : (
  <div
    style={{
      flex: 1,
      display: "flex",
      alignItems: "center",
      justifyContent: "center",
      color: "#555",
    }}
  >
    Los cortes 2D aparecerán aquí
  </div>
)}
```

- [ ] **Step 3: Verificar que el proyecto compila sin errores**

```bash
cd "/home/stivenson/projects/Semillero DSI/project-MRI/frontend"
npm run build 2>&1 | tail -20
```

Esperado: sin errores ni warnings de variables no usadas relacionadas con lo eliminado.

- [ ] **Step 4: Probar manualmente en el navegador**

```bash
cd "/home/stivenson/projects/Semillero DSI/project-MRI/frontend"
npm run dev
```

Abrir `http://localhost:5173`. Verificar:

1. Los 3 paneles (Axial, Sagital, Coronal) aparecen visibles en la franja inferior desde el inicio, sin necesidad de hacer clic.
2. Cada panel muestra la imagen del corte correspondiente con un spinner mientras carga.
3. Los sliders de cada panel actualizan la imagen del corte en ese panel.
4. Los sliders también mueven los planos en el canvas 3D.
5. Al cambiar de volumen (via chat o controles), los paneles recargan correctamente.
6. Sin volumen seleccionado (estado inicial antes de que el chat seleccione uno), la franja inferior muestra "Los cortes 2D aparecerán aquí".

- [ ] **Step 5: Commit**

```bash
cd "/home/stivenson/projects/Semillero DSI/project-MRI"
git add frontend/src/MainViewer.jsx
git commit -m "feat(viewer): reemplazar franja inferior con paneles fijos de corte 2D"
```
