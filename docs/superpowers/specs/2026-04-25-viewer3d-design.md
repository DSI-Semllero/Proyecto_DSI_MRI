# Visor 3D Ortogonal — Diseño

**Fecha:** 2026-04-25  
**Autor:** Jhan (Bloque B — Frontend)  
**Estado:** Aprobado

---

## Resumen

Agregar un viewer 3D interactivo a la Plataforma Interactiva de BrainWeb. El viewer muestra los tres cortes MRI (axial, sagital, coronal) como planos texturizados en una escena Three.js con zoom y rotación libre mediante OrbitControls.

---

## Arquitectura

### Archivos modificados

| Archivo | Cambio |
|---|---|
| `frontend/src/App.jsx` | Switch por pathname: `/` → landing, `/demo` → DemoApiViewer, `/viewer` → SliceViewer3D |
| `frontend/src/DemoApiViewer.jsx` | Agrega botón "Ver en 3D ↗" junto al volumen activo |

### Archivos nuevos

| Archivo | Descripción |
|---|---|
| `frontend/src/SliceViewer3D.jsx` | Componente principal del viewer — canvas Three.js + sliders + dropdown |

### Dependencias nuevas

```bash
npm install three @react-three/fiber @react-three/drei
```

---

## Landing (`/`)

`App.jsx` en la ruta raíz muestra una página con dos cards de acceso:

1. **Visor 3D Ortogonal** → `/viewer` (card azul)
2. **Explorador de Volúmenes** → `/demo` (card verde)

Sin react-router. El switch es manual por `window.location.pathname`.

---

## Componente SliceViewer3D

### Estructura

```
SliceViewer3D (página completa)
├── header institucional (logo + título)
├── dropdown selector de volumen
├── OrthoCanvas (Canvas de @react-three/fiber, altura ~60vh)
│   ├── ambientLight
│   ├── OrthogonalPlanes — 3 meshes con PlaneGeometry + MeshBasicMaterial(texture)
│   │   ├── Axial    → rotation.x = -π/2, posición Y=0
│   │   ├── Coronal  → sin rotación,      posición Z=0
│   │   └── Sagital  → rotation.y = -π/2, posición X=0
│   ├── Html labels (Axial/Sagital/Coronal) — @react-three/drei
│   │   └── colores: azul=axial, naranja=coronal, verde=sagital
│   └── OrbitControls — @react-three/drei (zoom + rotación libre)
└── panel de 3 sliders (uno por eje, debajo del canvas)
```

### Flujo de datos

1. Al montar, lee `?volumeId=` de la URL (si existe) o espera selección en dropdown.
2. Hace `GET /api/volumes?page_size=200` para poblar el dropdown.
3. Para cada eje: `GET /api/volumes/{id}/slice?axis=X&index=N` → PNG.
4. El PNG se convierte en `THREE.Texture` vía `THREE.TextureLoader` y se aplica al plano.
5. Al mover un slider → debounce 150ms → nuevo fetch → nueva textura.
6. OrbitControls maneja zoom y rotación sin tocar los datos.

### Sliders

- Rango fijo: `0–180` (BrainWeb SBD es siempre 181³; el API clampea internamente).
- Valor por defecto: `90` (coincide con el default del API: mitad del eje).
- Debounce 150ms: fetch solo se dispara cuando el usuario deja de mover.
- Feedback durante carga: `opacity: 0.5` en el plano correspondiente.

---

## Integración con DemoApiViewer (`/demo`)

- Se agrega un botón **"Ver en 3D ↗"** junto al volumen activo.
- Al hacer clic: `window.location.href = '/viewer?volumeId=' + selectedId`.
- El resto del componente queda intacto.

---

## Estados y errores

| Situación | Comportamiento |
|---|---|
| Cargando dropdown | Spinner centrado en la página |
| Cargando textura de un plano | Plano semitransparente (opacity 0.5) |
| Error de API (404 / red) | Plano gris con texto "Sin datos" |
| Sin volumeId en URL | Canvas muestra "Seleccioná un volumen", dropdown sin preselección |

---

## Fuera de scope

- Sincronización entre planos (mover axial no mueve sagital).
- Windowing / ajuste de brillo-contraste.
- Anotaciones o mediciones sobre los cortes.
- Persistencia del índice de slice en la URL.
- Tests automatizados nuevos (verificación manual).

---

## Checklist de verificación manual

1. `/` → se ven las 2 cards, cada link navega correcto.
2. `/demo` → todo igual que antes + botón "Ver en 3D ↗" visible.
3. `/viewer` directo → dropdown funciona, canvas carga los 3 planos.
4. Desde `/demo` → "Ver en 3D ↗" → `/viewer` con volumeId correcto en URL.
5. Mover un slider → plano se actualiza con nueva textura.
6. OrbitControls: zoom con scroll, rotación arrastrando.
