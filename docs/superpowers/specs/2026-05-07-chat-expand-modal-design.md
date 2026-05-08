# Chat Expand Modal — Diseño

**Fecha:** 2026-05-07

## Contexto

El chat embebido en el sidebar izquierdo de `MainViewer` tiene espacio limitado (entre 220px y ~40% del sidebar). Los mensajes largos del asistente o conversaciones extensas son incómodas de leer. Se necesita una vía rápida para abrir el chat en un espacio más amplio sin abandonar el visor.

## Solución

Añadir un ícono de "expandir" en el header del `ChatPanel` (variante `embedded`) que abra el chat en un modal centrado más grande. El modal reutiliza el mismo `ChatPanel` y el mismo estado de `useChatStore` — no hay duplicación de estado ni de lógica.

---

## Componentes afectados

| Archivo | Cambio |
|---|---|
| `frontend/src/ChatPanel.jsx` | Añadir prop `onExpand` + ícono expand en header del modo `embedded` |
| `frontend/src/MainViewer.jsx` | Añadir estado `chatModalOpen`, renderizar overlay + `ChatPanel` modal |

---

## Diseño detallado

### 1. Ícono en ChatPanel (variante embedded)

- Posición: header del panel, a la derecha del título "🤖 Asistente MRI"
- Ícono: SVG de flechas "expand" (arrows pointing outward), 15×15px
- Color: `#8b949e`, hover: `rgba(139,148,158,0.15)` de fondo
- Tooltip: `title="Abrir chat en ventana grande"`
- Solo visible cuando `variant === "embedded"` y el panel no está minimizado
- Nueva prop: `onExpand?: () => void` — si no se pasa, el ícono no aparece

### 2. Modal en MainViewer

**Estado nuevo:**
```js
const [chatModalOpen, setChatModalOpen] = useState(false);
```

**Overlay (fondo):**
- `position: fixed`, `inset: 0`, `zIndex: 2000`
- `background: rgba(0,0,0,0.6)`, `backdropFilter: blur(3px)`
- Clic en el overlay cierra el modal

**Modal (contenedor):**
- `position: fixed`, centrado con `top/left 50%` + `transform: translate(-50%,-50%)`
- Desktop (≥768px): `width: min(660px, 90vw)`, `height: min(80vh, 700px)`
- Móvil (<768px): `width: 100vw`, `height: 100svh`, `border-radius: 0`
- `background: #161b22`, `border: 1px solid #30363d`, `border-radius: 14px`
- `box-shadow: 0 24px 64px rgba(0,0,0,0.7)`
- `display: flex`, `flexDirection: column`, `overflow: hidden`

**Contenido:**
- Renderiza `<ChatPanel variant="embedded" ... onExpand={undefined} />` — sin el ícono de expand (para no tener loop expand→expand)
- El header del ChatPanel en el modal muestra el botón `↺` (reset) y `×` (cerrar modal), igual que el modo `floating` existente. Para esto se pasa `onClose={() => setChatModalOpen(false)}` y el `ChatPanel` necesita saber que está en un contexto modal. Se implementa pasando `variant="modal"` o simplemente reusando `variant="floating"` con estilo override — la opción más simple es una pequeña variante interna.

**Implementación de `variant="modal"`:**
- Comparte el mismo `rootStyle` que `embedded` (sin posición fija, sin sombra propia)
- El header muestra `↺` y `×` como en `floating` (porque tiene `onClose`)
- No muestra el ícono `onExpand`

---

## Comportamiento responsive

| Pantalla | Ancho modal | Alto modal | Border-radius |
|---|---|---|---|
| Desktop ≥768px | `min(660px, 90vw)` | `min(80vh, 700px)` | 14px |
| Tablet 768–1024px | `90vw` | `80vh` | 14px |
| Móvil <768px | `100vw` | `100svh` | 0 |

La media query se implementa con un inline style calculado o con un `<style>` tag en el componente.

---

## Flujo de datos

```
MainViewer
  chatModalOpen: false
  setChatModalOpen(true)  ← onExpand desde ChatPanel embedded
  setChatModalOpen(false) ← clic overlay o × en modal

ChatPanel (embedded, sidebar)
  onExpand → setChatModalOpen(true)
  [muestra ícono expand]

ChatPanel (modal)
  onClose → setChatModalOpen(false)
  [sin ícono expand]
  [comparte messages/isLoading/etc. desde useChatStore via props]
```

---

## Estado conservado al abrir/cerrar modal

El estado del chat vive en `useChatStore` en `MainViewer`. Al abrir el modal se pasan las mismas props, por lo que el historial de mensajes, el modo y las opciones actuales son idénticos en ambas vistas. No hay sincronización adicional necesaria.

---

## Verificación

1. `npm run dev` — abrir el visor en `http://localhost:5173`
2. Seleccionar un volumen para que el chat muestre mensajes
3. Verificar que aparece el ícono expand (flechas) en el header del chat sidebar
4. Hacer hover → tooltip "Abrir chat en ventana grande"
5. Hacer clic → modal se abre centrado con el historial completo
6. Verificar tamaño en desktop (~660px ancho)
7. Enviar un mensaje desde el modal → aparece en sidebar al cerrar
8. Cerrar con `×` y con clic en overlay
9. Redimensionar a <768px → modal ocupa 100% pantalla
10. Verificar que el ícono expand no aparece dentro del modal (no loop)
