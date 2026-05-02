# Paneles fijos inferiores — Diseño

**Fecha:** 2026-05-02  
**Archivo afectado:** `frontend/src/MainViewer.jsx`

## Objetivo

Reemplazar los 3 paneles inferiores colapsables (Axial, Sagital, Coronal) por paneles siempre visibles y fijos en la franja inferior del visor principal.

## Contexto actual

`MainViewer.jsx` tiene dos piezas de UI para los cortes 2D:

1. **`BottomAxisHeader`** — cabecera clicable en la franja inferior que abre/cierra un panel flotante.
2. **`FloatingSlicePanel`** — panel superpuesto al canvas 3D, con animación de entrada/salida, imagen del corte y slider.

El estado que los gobierna: `panelExpanded`, `panelClosing`, `sliceHintReady`, `sliceHintDismissed`, más un efecto que los colapsa automáticamente 2 s después de cargar.

## Diseño objetivo

### Nuevo componente: `BottomSlicePanel`

Panel estático inline (no flotante), uno por eje. Estructura interna:

```
┌─────────────────────────────┐
│ AXIAL              [ 90 ]   │  ← cabecera: label coloreado + número slice
├─────────────────────────────┤
│                             │
│    <img del corte API>      │  ← imagen, objectFit: contain, fondo negro
│                             │
├─────────────────────────────┤
│  ══════════════════════     │  ← input range (slider)
└─────────────────────────────┘
```

- Borde lateral/superior con el color del eje (igual que `FloatingSlicePanel`).
- Carga la imagen desde `/api/volumes/{volumeId}/slice?axis={axis}&index={texIndex}`.
- Slider actualiza `indices[axis]` con debounce a `texIndices[axis]` (patrón existente, sin cambios).
- Altura fija de la franja: `~200px` para imagen visible; el canvas 3D ocupa `flex: 1` arriba.

### Cambios en `MainViewer`

| Qué | Acción |
|-----|--------|
| `BottomAxisHeader` | Eliminar componente |
| `FloatingSlicePanel` | Eliminar componente |
| `panelExpanded`, `panelClosing` | Eliminar estado |
| `sliceHintReady`, `sliceHintDismissed` | Eliminar estado |
| Efecto de colapso automático (2 s) | Eliminar |
| Tooltip "¿Ves axial, sagital...?" | Eliminar |
| `slice-float-layer` (grid absoluto sobre canvas) | Eliminar |
| `togglePanelExpanded`, `closePanelExpanded` | Eliminar funciones |
| Animaciones CSS `slicePanelFloatIn/Out`, `slicePanelClosing` | Eliminar |
| `div.bottom-panels` | Reemplazar contenido con 3 `BottomSlicePanel` |

### Layout resultante

```
┌──────────────────────────────────────────────────────┐
│  Cabecera institucional (fija)                       │
├──────────┬───────────────────────────────────────────┤
│  Chat /  │                                           │
│  Filtros │         Canvas 3D  (flex: 1)              │
│  (aside) │                                           │
│          ├───────────────────────────────────────────┤
│          │  AXIAL │ SAGITAL │ CORONAL  (~200px fijo) │
└──────────┴───────────────────────────────────────────┘
```

### Estado sin volumen seleccionado

Cuando `selectedId` es `null`, la franja inferior muestra el placeholder actual: "Los cortes 2D aparecerán aquí".

## Lo que NO cambia

- Lógica de `handleSlider` y debounce (`debounceRef`, `texIndices`).
- `MRICanvas` y `OrthoPlane` (canvas 3D sin tocar).
- Sidebar de chat, filtros, acordeón de Controles.
- `controlsHintReady/Dismissed` y su tooltip (el de Controles se mantiene).
- Responsive CSS existente para `.bottom-panels`.
- `Footer`.
