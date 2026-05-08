# Plataforma Interactiva de BrainWeb — Documento de Contexto Completo

> **Propósito de este documento:** Proveer contexto exhaustivo al sistema NotebookLM para que pueda responder preguntas sobre el proyecto, su arquitectura, decisiones de diseño, estado actual y trabajo académico asociado.

---

## Índice

1. [Identidad del proyecto](#1-identidad-del-proyecto)
2. [El problema que resuelve](#2-el-problema-que-resuelve)
3. [El dataset BrainWeb SBD](#3-el-dataset-brainweb-sbd)
4. [Arquitectura del sistema](#4-arquitectura-del-sistema)
5. [Backend — API REST Flask](#5-backend--api-rest-flask)
6. [Pipeline de datos](#6-pipeline-de-datos)
7. [Frontend — Dashboard React + Vite](#7-frontend--dashboard-react--vite)
8. [Asistente NLP con LLMs](#8-asistente-nlp-con-llms)
9. [Historia de Usuario HU-MRI-005 — Chatbot Wizard](#9-historia-de-usuario-hu-mri-005--chatbot-wizard)
10. [Historia de Usuario — Extender con IA para valor agregado](#10-historia-de-usuario--extender-con-ia-para-valor-agregado)
11. [Evolución del diseño — Specs y decisiones técnicas](#11-evolución-del-diseño--specs-y-decisiones-técnicas)
12. [Estado actual del código](#12-estado-actual-del-código)
13. [Pruebas automatizadas](#13-pruebas-automatizadas)
14. [Despliegue en producción](#14-despliegue-en-producción)
15. [Equipo y responsabilidades](#15-equipo-y-responsabilidades)
16. [Presentación académica — V Jornada Internacional de Ingenierías](#16-presentación-académica--v-jornada-internacional-de-ingenierías)
17. [Poster científico — ExpoTech 2026](#17-poster-científico--expotech-2026)
18. [Resultados e impacto](#18-resultados-e-impacto)
19. [Próximos pasos](#19-próximos-pasos)
20. [Glosario técnico](#20-glosario-técnico)

---

## 1. Identidad del proyecto

| Campo | Valor |
|---|---|
| **Nombre completo** | Análisis exploratorio de imágenes médicas con BrainWeb: Plataforma Web para Ciencia de Datos en Salud |
| **Nombre corto** | Plataforma Interactiva de BrainWeb / BrainViewer3D |
| **Institución** | Universidad Simón Bolívar — Sede Cúcuta |
| **Semillero** | DSI (Data Science Intelligence) |
| **Asesor** | Prof. Antonio José Bravo |
| **Idioma del proyecto** | Español (documentación, commits, guías) |
| **Convención de commits** | Commitizen: `type(scope): descripción` |
| **Repositorio** | GitHub — rama `main` |
| **URL producción** | `https://project-mri-production.up.railway.app/` |
| **Evento de presentación** | V Jornada Internacional de Ingenierías · ExpoTech 2026 |

### Integrantes

| Nombre | Rol |
|---|---|
| **Stivenson Rincón** | Arquitectura, backend, integración IA, infraestructura |
| **Manuel Marciales** | Endpoints de volúmenes, pipeline de datos |
| **Jhan Solano** | Frontend, visualización 3D (Bloque B) |
| **María Camila Roa** | Contenido temático, impacto en salud, ciencia de datos |

---

## 2. El problema que resuelve

### El problema

Entrenar modelos de inteligencia artificial para detectar enfermedades cerebrales requiere imágenes MRI del cerebro humano. Obtenerlas de pacientes reales implica:

- Restricciones de privacidad y ética médica
- Permisos institucionales complejos
- Imposibilidad de experimentación libre (no se puede "equivocar" con datos de pacientes reales)
- Falta de acceso para estudiantes e investigadores en países con recursos limitados

### La solución

**BrainWeb** (Universidad McGill) genera imágenes MRI cerebrales completamente **simuladas**, con parámetros controlados y conocidos. Esta plataforma toma ese dataset y lo hace accesible para cualquier persona desde el navegador, sin instalaciones, sin licencias, sin barreras.

### Por qué importa en salud

1. **Entorno seguro de formación:** estudiantes pueden experimentar, equivocarse y repetir análisis sin riesgo para ningún paciente.
2. **Reproducibilidad científica:** mismo volumen con los mismos parámetros produce exactamente el mismo resultado en cualquier parte del mundo — fundamental para ciencia de datos.
3. **Recurso completamente abierto:** funciona en el navegador, sin instalar nada, en cualquier computador. Cierra una brecha real para estudiantes de salud en Colombia que no tienen acceso a software de visualización de neuroimagen profesional.

---

## 3. El dataset BrainWeb SBD

### Qué es

El **Simulated Brain Database (SBD)** de BrainWeb es un conjunto de imágenes MRI cerebrales sintéticas creadas por la Universidad McGill. Son la referencia estándar ("ground truth") para evaluar algoritmos de procesamiento de neuroimagen.

### Dimensiones del dataset

```
108 volúmenes = 2 clases × 3 modalidades × 6 niveles de ruido × 3 niveles de RF
```

| Dimensión | Valores | Descripción |
|---|---|---|
| **Clase** | `normal`, `ms` | Cerebro sano vs. Esclerosis Múltiple |
| **Modalidad** | `T1`, `T2`, `PD` | Tipo de contraste MRI |
| **Ruido (pn)** | `0, 1, 3, 5, 7, 9` | Porcentaje de ruido gaussiano |
| **RF (%)** | `0, 20, 40` | Inhomogeneidad del campo de radiofrecuencia |

### Especificaciones técnicas de cada volumen

- **Resolución:** 181 × 217 × 181 vóxeles
- **Tamaño de vóxel:** 1 mm³ isotrópico
- **Formato original:** MINC comprimido (`.mnc.gz`)
- **Tamaño en disco:** 8–11 MB por archivo comprimido
- **Total en disco:** ~108 archivos `.mnc.gz`

### Parámetros en detalle

**Modalidades:**
- **T1:** Mejor detalle anatómico. La materia blanca aparece brillante, el líquido cefalorraquídeo oscuro. Contraste estándar para estudios de anatomía cerebral.
- **T2:** Resalta el edema y las lesiones. El LCR aparece brillante. La modalidad más efectiva para identificar placas de esclerosis múltiple.
- **PD (Densidad Protónica):** Contraste intermedio. Resalta tejidos con alta concentración de protones. Complementa T1 y T2.

**Ruido pn (Percent Noise):**
- Simula el ruido gaussiano del escáner real
- `pn=0%` — imagen perfecta, sin artefactos
- `pn=9%` — alta degradación visual
- Este gradiente es invaluable para entrenar modelos de **denoising** (eliminación de ruido)

**RF (Radio Frequency inhomogeneity):**
- Simula la inhomogeneidad del campo de radiofrecuencia del escáner físico
- Afecta la uniformidad de la señal a lo largo del volumen
- `rf=0` — campo perfectamente uniforme; `rf=40` — inhomogeneidad notable

### Identificadores de volumen

El ID sigue el patrón: `{clase}_{modalidad}_pn{ruido}_rf{rf}`

**Ejemplos:**
- `normal_t1_pn0_rf0` — Cerebro normal, T1, sin ruido, campo uniforme
- `ms_t2_pn7_rf20` — Esclerosis múltiple, T2, ruido alto, RF moderado
- `normal_pd_pn3_rf40` — Cerebro normal, densidad protónica, ruido moderado, RF alto

---

## 4. Arquitectura del sistema

```
┌─────────────────┐    ┌──────────────────────┐    ┌─────────────────────┐
│  Dataset        │    │  Backend             │    │  Frontend           │
│  BrainWeb       │───▶│  Flask API REST       │───▶│  React + Vite       │
│                 │    │                      │    │                     │
│  .mnc.gz        │    │  nibabel + numpy      │    │  Three.js (3D)      │
│  nibabel        │    │  Pillow (PNG)         │    │  @react-three/fiber │
│  numpy          │    │  index.jsonl          │    │  Vite proxy         │
└─────────────────┘    │                      │    └─────────────────────┘
                       │  ┌────────────────┐  │
                       │  │  LLM           │  │
                       │  │  HuggingFace   │  │
                       │  │  Llama 3.1 8B  │  │
                       │  │  Llama 3.3 70B │  │
                       │  └────────────────┘  │
                       └──────────────────────┘
```

**Flujo de datos completo:**

```
BrainWeb SBD → download_sbd.py → .mnc.gz en disco → rebuild_index.py → index.jsonl
     ↓
Flask API → index_service (carga y filtra) → file_service (convierte MNC→NIfTI)
     ↓
Endpoints REST → cortes PNG normalizados P2-P98 → React frontend
     ↓
MainViewer (Three.js canvas 3D + paneles 2D) + ChatPanel (asistente NLP)
```

### Stack tecnológico completo

| Capa | Tecnología | Versión |
|---|---|---|
| Backend framework | Flask | Python |
| Neuroimagen I/O | nibabel | — |
| Procesamiento numérico | numpy | — |
| Generación de imágenes PNG | Pillow | — |
| Servidor WSGI producción | gunicorn | — |
| Frontend framework | React | 19.2.4 |
| Build tool | Vite | — |
| Visualización 3D | Three.js | 0.184.0 |
| Integración React-Three | @react-three/fiber | 9.6.0 |
| Helpers 3D | @react-three/drei | 10.7.7 |
| Lectura NIfTI en browser | nifti-reader-js | 0.8.0 |
| LLM wizard (selección) | Llama 3.1 8B Instruct | HuggingFace |
| LLM Q&A (análisis) | Llama 3.3 70B Instruct | HuggingFace |
| Deploy | Railway | Docker |

---

## 5. Backend — API REST Flask

### Estructura de archivos

```
DataBase/api/
├── app.py                  # Flask entry point, registra blueprints
├── config.py               # Constantes de rutas (BASE_DIR, DATA_DIR, INDEX_FILE...)
├── requirements.txt        # Dependencias Python
├── gunicorn.conf.py        # Configuración WSGI para producción
├── routes/
│   ├── volumes.py          # Blueprint: endpoints de volúmenes
│   └── chat.py             # Blueprint: endpoint del asistente NLP
└── services/
    ├── index_service.py    # Carga JSONL, normaliza paths, filtra, pagina
    ├── file_service.py     # Resuelve paths, valida existencia, convierte MNC→NIfTI
    └── chat_service.py     # Orquesta llamadas a LLMs (HuggingFace Inference API)
```

### Endpoints implementados

| Método | Endpoint | Descripción |
|---|---|---|
| `GET` | `/api/volumes` | Lista volúmenes con paginación y filtros |
| `GET` | `/api/volumes/<volume_id>` | Detalle de un volumen específico |
| `GET` | `/api/volumes/<volume_id>/download` | Descarga el archivo `.mnc.gz` original |
| `GET` | `/api/volumes/<volume_id>/nifti` | Convierte y descarga en formato NIfTI (`.nii.gz`) on-the-fly |
| `GET` | `/api/volumes/<volume_id>/slice` | Extrae un corte 2D como PNG. Params: `axis` (axial/sagital/coronal), `index` (0–180) |
| `POST` | `/api/chat` | Asistente NLP: wizard de selección + Q&A sobre volumen activo |

**Endpoints pendientes (Camila):** `/api/health`, `/api/config`, `/api/runs`, `/api/stats`

### Filtros disponibles en `/api/volumes`

| Parámetro | Valores | Ejemplo |
|---|---|---|
| `class` | `normal`, `ms` | `?class=ms` |
| `modality` | `T1`, `T2`, `PD` | `?modality=T2` |
| `noise` | `0,1,3,5,7,9` | `?noise=5` |
| `rf` | `0,20,40` | `?rf=20` |
| `page` | entero | `?page=1` |
| `page_size` | entero | `?page_size=200` |

### Rendimiento

- **Tiempo de respuesta:** < 500 ms en todos los endpoints
- **Índice en memoria:** `index_service` carga el JSONL completo al arrancar
- **Conversiones ligeras:** nibabel convierte MNC→NIfTI en memoria sin archivos temporales

### Configuración de paths (`config.py`)

El sistema resuelve paths de forma portable entre Windows y Linux. El índice JSONL almacena paths relativos con forward slashes (`data/raw/normal/T1/...`). En tiempo de ejecución, `index_service` los convierte a rutas absolutas usando `DATA_DIR` definida en `config.py`. Nunca se almacenan rutas absolutas en el índice.

---

## 6. Pipeline de datos

### Descarga desde BrainWeb

```bash
python DataBase/scripts/download_sbd.py
```

- **Sujeto normal:** `POST /cgi/brainweb1` (alias `ICBM normal`)
- **Sujeto MS:** `POST /cgi/brainweb2` (alias `AI msles2`)
- Controlado por `DataBase/config/download_config.json`
- Guarda logs de ejecución en `DataBase/metadata/runs/run_*.json`

### Regeneración del índice

```bash
python DataBase/scripts/rebuild_index.py
```

- Escanea `DataBase/data/raw/` recursivamente
- Escribe 108 entradas en `DataBase/metadata/volumes/index.jsonl`
- Usa `Path.as_posix()` para garantizar paths portables (nunca backslashes)

### Procesamiento de imágenes (pipeline de cortes)

```
.mnc.gz  →  nibabel (carga en memoria)  →  NIfTI array  →  corte 2D numpy
    →  normalización P2–P98 (percentil 2 y 98)  →  Pillow (escala grises)  →  PNG
```

La **normalización P2–P98** es clave: en lugar de mostrar los valores brutos de intensidad MRI (que tienen distribuciones muy sesgadas), se recortan al percentil 2 y 98. Esto elimina artefactos de brillo y garantiza que cada modalidad se vea con el contraste correcto, independientemente de los valores absolutos.

### Estructura de datos en disco

```
DataBase/data/raw/
├── normal/
│   ├── T1/    (18 archivos .mnc.gz: pn0-pn9 × rf0/20/40)
│   ├── T2/    (18 archivos)
│   └── PD/    (18 archivos)
└── ms/
    ├── T1/    (18 archivos)
    ├── T2/    (18 archivos)
    └── PD/    (18 archivos)

DataBase/metadata/volumes/index.jsonl   (108 líneas JSON)
DataBase/metadata/runs/                 (logs de descarga)
```

### Formato de entrada en `index.jsonl`

```json
{
  "volume_id": "normal_t1_pn0_rf0",
  "class": "normal",
  "modality": "T1",
  "noise": 0,
  "rf": 0,
  "path": "data/raw/normal/T1/normal_t1_pn0_rf0.mnc.gz",
  "size_bytes": 9437184
}
```

---

## 7. Frontend — Dashboard React + Vite

### Estructura de archivos

```
frontend/src/
├── App.jsx              # Landing page + routing manual por pathname
├── MainViewer.jsx       # Componente principal: sidebar + canvas 3D + paneles 2D
├── ChatPanel.jsx        # Panel del chat (variantes: embedded, floating, modal)
├── ChatFab.jsx          # Botón FAB flotante del asistente
├── useChatStore.js      # Hook de estado centralizado del chat
├── MRIViewer.jsx        # Viewer legacy para NIfTI local
├── DemoApiViewer.jsx    # Explorador de volúmenes con filtros
├── SliceViewer3D.jsx    # Viewer 3D ortogonal alternativo
└── Footer.jsx           # Pie de página
```

### Routing

El routing es manual por `window.location.pathname`:
- `/` → `MainViewer` (visor principal)
- `/viewer` → `MainViewer`
- `/demo` → `MainViewer` (misma vista)
- Cualquier otra → Viewer legacy NIfTI

### Layout de MainViewer

```
┌────────────────────────────────────────────────────────────┐
│  HEADER (Universidad Simón Bolívar + título BrainWeb SBD)  │
├──────────────────────┬─────────────────────────────────────┤
│  SIDEBAR (260–360px) │  CONTENT-COL (flex: 1)              │
│  ┌────────────────┐  │  ┌─────────────────────────────┐    │
│  │ ⚙ CONTROLES   │  │  │  CANVAS 3D (Three.js)        │    │
│  │ (acordeón)     │  │  │  3 planos ortogonales        │    │
│  │ • Clase        │  │  │  OrbitControls (zoom+rotar)  │    │
│  │ • Modalidad    │  │  └─────────────────────────────┘    │
│  │ • Ruido        │  │  ┌─────┐  ┌─────┐  ┌─────┐         │
│  │ • RF           │  │  │AXIAL│  │SAG. │  │COR. │         │
│  │ • Volumen      │  │  │PNG  │  │PNG  │  │PNG  │         │
│  └────────────────┘  │  │     │  │     │  │     │         │
│  ┌────────────────┐  │  │slid.│  │slid.│  │slid.│         │
│  │ 🤖 CHAT       │  │  └─────┘  └─────┘  └─────┘         │
│  │ (embebido)     │  │                                     │
│  │ ↗ [expand]    │  │                                     │
│  └────────────────┘  │                                     │
├──────────────────────┴─────────────────────────────────────┤
│  FOOTER                                                    │
└────────────────────────────────────────────────────────────┘
```

### Canvas 3D — MRICanvas

- Implementado con `@react-three/fiber` (React wrapper de Three.js)
- **Cámara:** posición `[3, 3, 3]`, fov 50
- **Controles:** `OrbitControls` — zoom y rotación libre, sin pan
- **Planos ortogonales:** 3 `OrthoPlane`, cada uno carga textura PNG desde el endpoint `/slice`
  - Axial: rotación `[-π/2, 0, 0]`, posición en eje Y
  - Sagital: rotación `[0, -π/2, 0]`, posición en eje X
  - Coronal: rotación `[0, 0, 0]`, posición en eje Z
- La posición de cada plano se normaliza: `p(idx) = (idx - 90) / 90` → rango -1 a 1
- **Detección de WebGL:** si el navegador no soporta WebGL, muestra un banner de aviso con recomendación de usar Google Chrome

### Paneles 2D inferiores — BottomSlicePanel

Tres paneles fijos (uno por eje), cada uno contiene:
1. **Header:** nombre del eje + índice numérico del corte actual
2. **Imagen:** corte PNG cargado desde `/api/volumes/{id}/slice?axis={axis}&index={idx}`
3. **Slider:** rango 0–180, color distintivo por eje

Colores por eje:
- Axial: `#4fc3f7` (cian)
- Sagital: `#81c784` (verde)
- Coronal: `#ffb74d` (naranja)

### Precarga inteligente de cortes

Al seleccionar un volumen, el sistema precarga los 540 cortes (180 × 3 ejes) en background:
- **Orden:** radiante desde el centro (índice 90) hacia afuera — `90±1, 90±2, ... 90±90`
- **Paralelismo:** 6 imágenes en paralelo cada 50 ms
- **Cancelable:** si el usuario cambia de volumen antes de completar la precarga

### Debounce en sliders

- El slider actualiza `indices` inmediatamente (respuesta visual instantánea)
- Después de 50 ms sin movimiento, actualiza `texIndices` (dispara la carga real desde la API)
- Evita saturar la API mientras el usuario arrastra el slider

### Responsive design

| Breakpoint | Comportamiento |
|---|---|
| > 1920px | Sidebar 360px |
| > 1440px | Sidebar 320px |
| < 768px (tablet) | Layout columnar — sidebar arriba, canvas abajo; filtros en 1 columna |
| < 480px | Ajustes adicionales de altura |

### ChatPanel — variantes

El componente acepta tres variantes:

| `variant` | Uso | Descripción |
|---|---|---|
| `embedded` | Sidebar izquierdo | Siempre visible, minimizable, con ícono expand |
| `floating` | FAB bottom-right | Posición fija, dimensiones máximas adaptadas |
| `modal` | Modal centrado | Abre al hacer clic en el ícono expand del embedded |

### Modal expandido del chat

Al hacer clic en el ícono ↗ (flechas expand) del header del chat embebido:
- Se abre un overlay oscuro (`rgba(0,0,0,0.6)` + `backdrop-filter: blur(3px)`)
- El modal se centra en la pantalla: `min(660px, 90vw)` × `min(80vh, 700px)`
- En móvil < 768px: ocupa `100vw × 100svh` sin border-radius
- El historial de mensajes y el estado del chat se comparten sin duplicación (mismo `useChatStore`)
- Se cierra con el botón ✕ o haciendo clic fuera del modal

---

## 8. Asistente NLP con LLMs

### Arquitectura del chat

```
Usuario (texto libre o botones de opción)
    ↓
useChatStore.js (estado: messages, mode, resolvedParams)
    ↓
POST /api/chat  { messages[], resolved_params, volume_id?, mode? }
    ↓
routes/chat.py → services/chat_service.py
    ↓
HuggingFace Inference API
    ├── Llama 3.1 8B Instruct  → modo wizard (selección de volumen)
    └── Llama 3.3 70B Instruct → modo Q&A (preguntas sobre el volumen activo)
    ↓
Respuesta JSON:
{
  "message": "...",
  "options": ["...", "..."],
  "resolved_params": { "class": "ms", "modality": "T2", "noise": "7", "rf": "0" },
  "volume_id": "ms_t2_pn7_rf0",
  "approximated": false,
  "approximation_note": null,
  "restart_wizard": false
}
    ↓
Frontend actualiza filtros y selecciona el volumen automáticamente
```

### Modos de operación

| Modo | Descripción | LLM usado |
|---|---|---|
| `routing` | Menú principal con 3 opciones iniciales | — (local) |
| `wizard` | Guía secuencial para seleccionar los 4 parámetros del volumen | Llama 3.1 8B |
| `general_qa` | Preguntas generales sobre neuroimagen sin volumen seleccionado | Llama 3.3 70B |
| `volume_qa` | Preguntas sobre el volumen actualmente cargado en el visor | Llama 3.3 70B |

### Flujo del wizard (modo `wizard`)

El LLM guía al usuario con UNA pregunta a la vez:

1. **Clase:** "¿Qué tipo de cerebro quieres explorar?" → [Normal] [Esclerosis Múltiple]
2. **Modalidad:** "¿En qué modalidad prefieres visualizarlo?" → [T1] [T2] [PD]
3. **Ruido:** "¿Qué nivel de ruido/degradación quieres?" → [Sin ruido] [Bajo] [Moderado] [Alto]
4. **RF:** implícito o preguntado según contexto
5. **Resolución:** el sistema infiere el `volume_id` y actualiza el visor

**Capacidades del wizard:**
- Interpreta texto libre ("la que mejor muestre lesiones" → T2)
- Acepta sinónimos ("cerebro con esclerosis" → clase `ms`)
- Aproxima valores fuera de rango al más cercano válido (ej: "ruido 4%" → `pn=3` o `pn=5`)
- Funciona en español e inglés

### Reinicio del wizard (`restart_wizard`)

Cuando el usuario quiere ver otro volumen distinto:
- El LLM incluye el marcador `[RESTART_WIZARD]` al final de su respuesta
- El backend detecta el marcador, lo elimina del mensaje visible, y retorna `restart_wizard: true`
- El frontend conserva el historial de mensajes pero reinicia los parámetros
- También se dispara desde el botón "Ver otro volumen" que aparece tras completar el wizard

### Resolución inteligente desde `general_qa`

Si el usuario hace una pregunta de tipo general que implica buscar un volumen específico (ej: "muéstrame un cerebro con EM en T2 con bastante ruido"), el sistema puede resolver el volumen directamente desde el modo `general_qa` sin necesidad de pasar por el wizard completo.

### Manejo de errores

- **HF_API_KEY ausente:** retorna `503` con mensaje descriptivo
- **Timeout de HuggingFace:** retorna `503`
- **JSON inválido del LLM:** manejo graceful con respuesta de fallback
- **Reintentos:** el frontend permite hasta 7 errores consecutivos antes de mostrar aviso

---

## 9. Historia de Usuario HU-MRI-005 — Chatbot Wizard

**ID:** HU-MRI-005  
**Título:** Implementación de Chatbot Flotante con NLP (Mistral-7B-Instruct) y Estrategia de Interacción Invertida tipo Wizard

### Definición

- **Como:** Estudiante o investigador de neuroimagen que utiliza el dashboard de BrainViewer3D
- **Quiero:** Contar con un asistente (chat) flotante que me guíe proactivamente a través de preguntas secuenciales para configurar la visualización
- **Para:** Explorar los 108 volúmenes de MRI de forma intuitiva, sin necesidad de conocer previamente los parámetros técnicos del dataset BrainWeb

### Criterios de aceptación implementados

**A. Interfaz de usuario:**
- ✅ Botón Flotante (FAB): ícono circular en esquina inferior derecha (modo floating) y chat embebido en sidebar
- ✅ Inicio automático: al abrir el visor, el asistente saluda y lanza la primera pregunta del wizard
- ✅ Chips de selección: botones de opción para respuestas rápidas
- ✅ Manejo de texto libre: el usuario puede escribir en cualquier momento y el LLM lo interpreta

**B. Lógica de backend:**
- ✅ Llamada a HuggingFace Inference API
- ✅ Mapeo de intenciones: traduce conceptos abstractos a valores técnicos (`pn = 0, 1, 3, 5, 7, 9`)
- ✅ Prompt de sistema: instrucciones para que el LLM devuelva JSON estructurado `{class, modality, noise, rf}`

**C. Integración:**
- ✅ Sincronización: el estado del chat mueve automáticamente los filtros y selecciona el volumen en el dashboard
- ✅ Typing indicator: animación de 3 puntos pulsantes mientras se espera respuesta de la IA

### Ejemplo de conversación del wizard

```
[IA]:   ¿Qué tipo de cerebro quieres explorar?
        > [Normal] [Esclerosis Múltiple (EM)]

[User]: [Esclerosis Múltiple (EM)]

[IA]:   ¿En qué modalidad prefieres visualizarlo?
        > [T1] [T2] [PD]

[User]: "La que mejor muestre las lesiones"

[IA]:   Para identificar placas de EM, la modalidad T2 es la más efectiva.
        ¿Confirmas T2?  > [Sí, usar T2] [No, elegir otra]

[User]: [Sí, usar T2]

[IA]:   ¿Qué nivel de ruido quieres?
        > [Bajo (1%)] [Moderado (5%)] [Alto (9%)]

[User]: [Moderado (5%)]

[IA]:   ✅ ¡Configuración completa! Volumen: EM, T2, Ruido 5%.
        Actualizando el visor 3D...
```

### Ventaja competitiva

- **Eliminación de la curva de aprendizaje:** el usuario no necesita conocer los parámetros técnicos de BrainWeb
- **Tutoría virtual:** la interacción invertida enseña qué buscar en cada patología
- **Arquitectura ligera:** sin entrenamiento local ni hardware pesado — solo llamadas a API

---

## 10. Historia de Usuario — Extender con IA para valor agregado

Documento de propuesta de capacidades adicionales con IA para el proyecto MRI:

### Propuesta de nueva capacidad

Integrar un asistente (chat) replegable en el dashboard que actúe como **puente inteligente** hacia los 108 volúmenes simulados:

- La IA en backend llama a un LLM ligero y generalista
- Traduce descripciones humanas (`"esclerosis con alta interferencia"`) e infiere el volumen más cercano
- No hay entrenamiento — solo llamadas a modelos pre-entrenados via HuggingFace

### Valor diferencial

La ventaja competitiva reside en **transformar un visor técnico en una herramienta pedagógica intuitiva** que:
- Elimina la necesidad de conocer los rangos específicos de simulación
- Combina visualización 3D en Three.js con interfaz conversacional integrada
- Posiciona el proyecto como **plataforma de entrenamiento clínico superior**
- Permite a los estudiantes validar hipótesis visuales de forma inmediata y natural

---

## 11. Evolución del diseño — Specs y decisiones técnicas

El proyecto documenta sus decisiones de diseño en `docs/superpowers/specs/`. Cada spec incluye contexto, propuesta de arquitectura, componentes afectados y criterios de verificación.

### Spec 1: Viewer 3D Ortogonal (2026-04-25)

**Objetivo:** Agregar visualización 3D interactiva con Three.js al visor existente.

**Decisiones clave:**
- Usar `@react-three/fiber` como wrapper de React para Three.js
- 3 planos ortogonales texturizados con PNGs desde la API
- `OrbitControls` para rotación libre y zoom
- Sliders independientes por eje (0–180)
- Debounce de 150ms en sliders para no saturar la API

### Spec 2: Asistente Conversacional NLP (2026-05-01)

**Objetivo:** Añadir un chatbot que permita seleccionar volúmenes por lenguaje natural.

**Decisiones clave:**
- **Principio fundamental:** "Dos caminos, un solo estado" — los filtros manuales y el chat modifican el mismo estado, no hay duplicación
- Arquitectura: `ChatFab.jsx` + `ChatPanel.jsx` + `useChatStore.js` en frontend; `POST /api/chat` + `chat_service.py` en backend
- LLM: Mistral/Llama vía HuggingFace Inference API (sin entrenamiento propio)
- El backend retorna `volume_id` cuando resuelve todos los parámetros
- `approximated: true` cuando se aproxima un valor fuera de rango

### Spec 3: Reinicio del Wizard con historial conservado (2026-05-02)

**Problema:** Después de completar el wizard, el usuario no tenía forma clara de buscar otro volumen.

**Solución:**
- Mensaje de seguimiento automático ("¿Qué quieres hacer ahora?") 800ms después de resolver el volumen
- Botón "Ver otro volumen" en el chat
- El LLM puede detectar la intención de ver otro volumen y emitir `[RESTART_WIZARD]`
- El wizard reinicia con parámetros vacíos pero conservando el historial de mensajes

### Spec 4: Paneles 2D fijos inferiores (2026-05-02)

**Problema:** Los paneles de cortes 2D eran flotantes y colapsables, lo que requería demasiada interacción.

**Solución:**
- Reemplazar los paneles flotantes por 3 `BottomSlicePanel` fijos en la parte inferior del content-col
- Siempre visibles: axial (cian), sagital (verde), coronal (naranja)
- Cada panel: imagen PNG + slider + header coloreado

### Spec 5: Sidebar reorganizado — Controles arriba, Chat abajo (2026-05-02)

**Problema:** El chat y los controles de filtro competían por espacio en el sidebar.

**Solución:**
- Controles en accordion expandido por defecto (flex: 0 0 auto)
- Chat toma el espacio restante (flex: 1, minHeight: 220px)
- Eliminar los hints y tooltips de orientación (innecesarios tras pruebas de uso)

### Spec 6: Ícono expand + Modal centrado del chat (2026-05-07)

**Problema:** El chat embebido en el sidebar tiene espacio limitado para conversaciones largas.

**Solución:**
- Ícono SVG de flechas "expand" en el header del ChatPanel embebido
- Al hacer clic: modal centrado `min(660px, 90vw)` × `min(80vh, 700px)`
- En móvil < 768px: ocupa 100% de la pantalla (patrón estándar de apps de chat)
- El modal reutiliza `ChatPanel` con `variant="modal"` y el mismo `useChatStore` — sin duplicar estado

---

## 12. Estado actual del código

### Últimos commits (mayo 2026)

| Hash | Tipo | Descripción |
|---|---|---|
| `75636cd` | feat | Aviso de WebGL no soportado en el visor 3D |
| `24d34b9` | test | Detectar NTFS via findmnt para xfail de permisos |
| `32ea69b` | feat | Ícono expand chat + modal centrado responsive |
| `8c891df` | docs | Corregir diagrama — mensaje determinístico al resolver volumen |
| `85b5cef` | test | Cubrir gaps identificados en auditoría de flujos |
| `a4f27c1` | fix | Mensaje determinístico al resolver volumen desde general_qa |
| `a7a5bf6` | feat | Resolución inteligente de volumen desde general_qa sin wizard |
| `710e0f7` | feat | general_qa responde sobre volumen cargado usando volume_id como contexto |
| `d5ae89f` | feat | Routing inicial + modo general_qa + tests completos |
| `beebdbd` | feat | Reemplazar franja inferior con paneles fijos de corte 2D |
| `443d839` | refactor | Eliminar paneles flotantes y lógica de toggle |

### Features implementadas

- ✅ API REST completa (5 endpoints de volúmenes + chat)
- ✅ Descarga y pipeline de 108 volúmenes BrainWeb
- ✅ Índice JSONL portable (Windows + Linux)
- ✅ Visor 3D ortogonal con Three.js
- ✅ Paneles 2D fijos (axial, sagital, coronal)
- ✅ Precarga inteligente de cortes en background
- ✅ Asistente NLP — modo wizard (Llama 3.1 8B)
- ✅ Asistente NLP — modo Q&A general (Llama 3.3 70B)
- ✅ Asistente NLP — modo Q&A sobre volumen activo
- ✅ Resolución inteligente de volumen desde general_qa
- ✅ Reinicio del wizard conservando historial
- ✅ Chat embebido en sidebar (reorganizado: controles arriba, chat abajo)
- ✅ Modal expandido del chat (responsive: 660px desktop, 100% móvil)
- ✅ Banner WebGL no soportado
- ✅ Deploy en Railway (Docker + gunicorn)
- ✅ Suite de tests (125 passing, 1 xfailed esperado en NTFS)

### Pendiente

- ⏳ Endpoints Camila: `/api/health`, `/api/config`, `/api/runs`, `/api/stats`
- ⏳ Tests para `/nifti` y `/slice` endpoints

---

## 13. Pruebas automatizadas

### Ejecutar tests

```bash
cd DataBase/api && /home/stivenson/venv-mri/bin/python -m pytest tests/ -v
```

### Resultado actual

```
125 passed, 1 xfailed in ~33s
```

El `xfailed` es `test_entrypoint_exists_and_executable` — esperado en desarrollo sobre NTFS (partición Windows). En CI/Linux/Railway pasa normalmente.

### Cobertura por archivo

| Archivo de test | Qué prueba |
|---|---|
| `test_volumes_api.py` | Endpoints list, pagination, filters, detail, download, 404s, 108 volúmenes en disco, paths portables |
| `test_chat_api.py` | Routing del chat, llamadas a LLMs (con mocks), manejo de errores, campos de respuesta |
| `test_chat_integration.py` | Flujos completos de wizard y Q&A con LLM real (requiere `HF_API_KEY`) |
| `test_chat_service.py` | Aproximación de parámetros, mapeo de sinónimos, lógica de selección de volumen |
| `test_deploy.py` | Configuración de deploy: DATA_DIR env var, SPA fallback, gunicorn config, entrypoint.sh, Dockerfile |

### Nota sobre tests de integración

`test_chat_integration.py` hace llamadas reales a HuggingFace (puede tardar 10–30s cada uno). Se omiten automáticamente si `HF_API_KEY` no está configurada:

```bash
# Para omitirlos en CI:
pytest tests/ -v --ignore=tests/test_chat_integration.py
```

---

## 14. Despliegue en producción

### Infraestructura

- **Plataforma:** Railway
- **URL:** `https://project-mri-production.up.railway.app/`
- **Servidor WSGI:** gunicorn (configurado en `gunicorn.conf.py`)
- **Container:** Docker (multistage build)

### Archivos de deploy

| Archivo | Propósito |
|---|---|
| `Dockerfile` | Build multistage: instala dependencias Python + copia build del frontend |
| `entrypoint.sh` | Script de arranque: verifica datos, descarga si necesario, inicia gunicorn |
| `railway.toml` | Configuración de Railway (vars de entorno, comandos) |
| `gunicorn.conf.py` | Workers, puerto (desde `PORT` env var), timeout |

### Variables de entorno requeridas

| Variable | Descripción |
|---|---|
| `HF_API_KEY` | API key de HuggingFace para llamadas a LLMs |
| `DATA_DIR` | Ruta al directorio de datos (override opcional) |
| `PORT` | Puerto para gunicorn (Railway lo asigna automáticamente) |

### Frontend en producción

El frontend se sirve como archivos estáticos desde Flask. El `Dockerfile` primero hace `npm run build` y luego copia el `dist/` al contenedor del backend. Flask implementa SPA fallback: cualquier ruta desconocida sirve `index.html`.

---

## 15. Equipo y responsabilidades

### División de trabajo

| Desarrollador | Bloque | Estado | Detalle |
|---|---|---|---|
| **Manuel Marciales** | Backend volúmenes | ✅ Completado | `routes/volumes.py`, `services/index_service.py`, `services/file_service.py` |
| **Camila Roa** | Endpoints auxiliares | ⏳ Pendiente | `/api/health`, `/api/config`, `/api/runs`, `/api/stats` — guía en `development_guides/camila_guide.md` |
| **Jhan Solano** | Frontend (Bloque B) | 🔄 En progreso | `MainViewer.jsx`, componentes de visualización |
| **Stivenson Rincón** | Arquitectura + IA + Deploy | 🔄 En progreso | Chat NLP, integración LLMs, Railway, specs de diseño |

### Guías de desarrollo

- `development_guides/manuel_guide.md` — paso a paso para implementar los endpoints de volúmenes
- `development_guides/camila_guide.md` — paso a paso para implementar health/config/runs/stats

---

## 16. Presentación académica — V Jornada Internacional de Ingenierías

**Evento:** V Jornada Internacional de Ingenierías  
**Título:** Análisis exploratorio de imágenes médicas con BrainWeb: Plataforma Web para Ciencia de Datos en Salud  
**Institución:** Semillero DSI · Universidad Simón Bolívar — Sede Cúcuta  
**Presentadores:** Stivenson Rincón (técnico) · María Camila Roa (impacto en salud)  
**Duración:** ~20 minutos

### Estructura de la presentación (10 diapositivas)

| Diap. | Presentador | Tema |
|---|---|---|
| 1 | Stivenson | Portada — presentación del proyecto |
| 2 | Stivenson | El problema que resolvemos (privacidad vs. datos simulados) |
| 3 | Stivenson | Arquitectura del sistema (Dataset → Backend Flask → Frontend React) |
| 4 | Stivenson | La API en acción (5 endpoints, < 500ms, pipeline .mnc.gz → PNG) |
| 5 | Camila | ¿Para qué sirve en salud? (3 beneficios: formación, reproducibilidad, acceso abierto) |
| 6 | Camila | El dataset: parámetros que importan (modalidad, ruido pn, RF, 3 vistas) |
| 7 | Camila | El asistente NLP: Llama 3.1 8B (selección) + Llama 3.3 70B (Q&A) |
| 8 | Stivenson | Visualización 2D y 3D interactiva (demo en vivo del dashboard) |
| 9 | Camila | Resultados e impacto (108 vol., < 500ms, 2 LLMs, recurso abierto) |
| 10 | Ambos | Conclusiones y próximos pasos |

### Mensajes clave de la presentación

- Los datos simulados permiten **experimentación libre sin barreras éticas ni de privacidad**
- Stack 100% Python y JavaScript, **libre y de código abierto**
- Todos los endpoints responden en **menos de 500 milisegundos**
- La plataforma funciona en el **navegador, sin instalar nada**, en cualquier computador
- "Transformar un visor técnico en una **herramienta pedagógica intuitiva**"

---

## 17. Poster científico — ExpoTech 2026

**Versión final del poster:** `poster_final_MRI_v3.pdf`  
**Evento:** ExpoTech 2026 · Semillero DSI · Universidad Simón Bolívar

### Secciones del poster

#### 1. Introducción
- Plataforma web para explorar imágenes MRI simuladas del dataset BrainWeb (McGill)
- Cubre cerebro normal y esclerosis múltiple (MS)
- Asistente NLP para seleccionar y consultar volúmenes mediante lenguaje natural

#### 2. Justificación
- Datos clínicos reales tienen restricciones de privacidad que impiden experimentación libre
- Los datos simulados con parámetros conocidos permiten análisis reproducible
- Entorno seguro y abierto para formación en neuroimagen aplicada a la salud

#### 3. Objetivos

**General:** Desarrollar una plataforma web para explorar imágenes MRI simuladas de BrainWeb.

**Específicos:**
- Construir API REST (Flask) para filtrar por modalidad, ruido y RF
- Visualizar volúmenes MRI 2D multiplanar y 3D con Three.js
- Normalizar intensidades con P2–P98 (percentiles 2 y 98)

#### 4. Marco Referencial
- **BrainWeb:** dataset sintético de MRI con parámetros conocidos (McGill)
- Permite análisis controlado de ruido e inhomogeneidades en imágenes médicas
- Base para evaluación objetiva de métodos de procesamiento ("ground truth")

#### 5. Metodología — Arquitectura

```
Dataset BrainWeb  →  Backend Python (Flask API)  →  Frontend JavaScript (React + Vite)
                           ↕
                  Modelos IA desde HuggingFace Inference API
                  • Llama 3.1 8B — Selección por lenguaje natural
                  • Llama 3.3 70B — Q&A contextual sobre volumen activo
```

**Pipeline de procesamiento:**
- Archivos `.mnc.gz` procesados con nibabel a formato NIfTI
- Cortes 2D ortogonales normalizados con P2–P98
- API REST con inferencia NLP para selección de volúmenes

#### 6. Resultados
- **108 volúmenes:** 2 clases × 3 modalidades × 6 ruidos × 3 RF
- API responde en **< 500 ms** en todos los endpoints
- Normalización P2–P98 mejora el contraste por modalidad
- La gráfica pn(%) vs. degradación visual muestra la degradación progresiva

#### 7. Asistente NLP

```
Usuario → LLM HuggingFace → Flask API → Dashboard 3D/2D
```

- Asistente conversacional guía la selección de volumen: clase, modalidad, ruido y RF
- LLM en HuggingFace infiere parámetros y actualiza los planos 2D/3D en tiempo real

#### 8. Conclusiones
- Pipeline completo: BrainWeb → MINC → NIfTI → PNG (P2-P98) ✅
- Visualización 2D/3D interactiva de 108 configuraciones ✅
- Asistente NLP con LLMs: selección por lenguaje natural ✅
- Arquitectura modular para nuevos métodos de procesamiento ✅
- Recurso abierto para formación en neuroimagen con inteligencia artificial ✅

---

## 18. Resultados e impacto

### Métricas del sistema

| Métrica | Valor |
|---|---|
| Volúmenes indexados | 108 |
| Tiempo de respuesta API | < 500 ms (todos los endpoints) |
| Modelos LLM integrados | 2 (Llama 3.1 8B + Llama 3.3 70B) |
| Tests automatizados | 125 passing |
| Cobertura de endpoints | 5/6 (pendiente: health/config/runs/stats) |
| Plataformas soportadas | Windows (desarrollo) + Linux (producción Railway) |

### Impacto educativo y científico

**Pipeline completo:**
- BrainWeb → MINC → NIfTI → PNG
- Normalización P2-P98 integrada
- Listo para ML e investigación reproducible

**Formación en IA aplicada a salud:**
- Recurso para estudiantes e investigadores en salud digital
- Neuroimagen accesible sin barreras de instalación ni costo
- Permite validar hipótesis visuales de forma inmediata y natural

**Arquitectura extensible:**
- Modular: nuevos datasets de neuroimagen se integran con solo correr `rebuild_index.py`
- Nuevos modelos de IA se integran añadiendo un modo en `chat_service.py`
- Nuevos métodos de procesamiento se añaden como servicios en `services/`

### Cierre de brecha de acceso

Hoy, muchos estudiantes de salud en Colombia no tienen acceso a software de visualización de neuroimagen profesional. Esta plataforma funciona en el navegador, sin instalar nada, en cualquier computador conectado a internet.

---

## 19. Próximos pasos

Identificados en la presentación y el poster:

| Prioridad | Próximo paso | Descripción |
|---|---|---|
| Alta | **Autenticación** | Login y roles de usuario (admin, investigador, estudiante) |
| Alta | **Endpoints Camila** | `/api/health`, `/api/config`, `/api/runs`, `/api/stats` |
| Media | **Más datasets** | Integrar otros datasets de neuroimagen (ADNI, OpenNeuro) |
| Media | **Segmentación IA** | Modelos de segmentación automática de lesiones de EM |
| Media | **Exportar reportes** | Generación de PDFs desde el dashboard con los cortes seleccionados |
| Baja | **Tests de usabilidad** | Evaluación formal con estudiantes de medicina y salud |
| Baja | **Tests `/nifti` y `/slice`** | Cobertura de los endpoints sin tests actuales |

---

## 20. Glosario técnico

### Términos de neuroimagen

| Término | Definición |
|---|---|
| **MRI / RM** | Magnetic Resonance Imaging — Imagen por Resonancia Magnética. Técnica de diagnóstico que usa campos magnéticos para generar imágenes del interior del cuerpo. |
| **BrainWeb** | Dataset sintético de imágenes MRI cerebrales creado por la Universidad McGill. Proporciona "ground truth" con parámetros controlados. |
| **SBD** | Simulated Brain Database — base de datos de cerebros simulados de BrainWeb. |
| **Vóxel** | Elemento volumétrico en 3D (equivalente al píxel en 2D). En este dataset: 1 mm³ isotrópico. |
| **T1** | Ponderación T1: tiempo de relajación longitudinal. La materia blanca aparece brillante. Mejor detalle anatómico. |
| **T2** | Ponderación T2: tiempo de relajación transversal. El LCR y edemas aparecen brillantes. Mejor para detectar lesiones de EM. |
| **PD** | Densidad Protónica. Contraste basado en la concentración de protones en el tejido. |
| **Ruido pn** | Percent Noise — porcentaje de ruido gaussiano añadido a la imagen simulada. |
| **RF** | Radio Frequency inhomogeneity — inhomogeneidad del campo de radiofrecuencia del escáner, que afecta la uniformidad de la imagen. |
| **Esclerosis Múltiple (EM)** | Enfermedad autoinmune que afecta la mielina del sistema nervioso central. Se manifiesta en imágenes MRI como placas hiperintensas en T2. |
| **Corte ortogonal** | Vista 2D del volumen 3D en uno de los tres planos anatómicos: axial (horizontal), sagital (lateral), coronal (frontal). |
| **Normalización P2–P98** | Técnica de normalización de contraste que recorta los valores de intensidad al percentil 2 y 98, eliminando artefactos de brillo y mejorando el contraste visual. |
| **Ground truth** | En el contexto de evaluación de algoritmos: la respuesta "correcta" conocida contra la cual se compara el resultado del algoritmo. BrainWeb provee ground truth porque los parámetros son exactamente conocidos. |
| **MINC / .mnc.gz** | Medical Image NetCDF — formato de neuroimagen desarrollado en McGill. Los archivos BrainWeb llegan en este formato comprimido. |
| **NIfTI / .nii.gz** | Neuroimaging Informatics Technology Initiative — estándar moderno de neuroimagen. La plataforma convierte MNC→NIfTI on-the-fly. |
| **nibabel** | Librería Python para leer y escribir formatos de neuroimagen (NIfTI, MINC, etc.). |

### Términos técnicos del sistema

| Término | Definición |
|---|---|
| **index.jsonl** | Archivo de índice en formato JSON Lines (una entrada JSON por línea) con los metadatos de los 108 volúmenes. |
| **Wizard** | Patrón de UX de "interacción invertida": en lugar de dejar al usuario frente a un formulario vacío, el sistema toma la iniciativa con preguntas secuenciales. |
| **FAB** | Floating Action Button — botón de acción flotante circular, el acceso principal al chat en modo flotante. |
| **HuggingFace Inference API** | Servicio en la nube de HuggingFace que permite llamar a modelos de lenguaje (LLMs) sin instalarlos localmente. |
| **Llama 3.1 8B** | Modelo de lenguaje de Meta con 8 mil millones de parámetros, usado para el wizard de selección de volúmenes. |
| **Llama 3.3 70B** | Modelo de lenguaje de Meta con 70 mil millones de parámetros, usado para Q&A contextual sobre volúmenes. |
| **OrbitControls** | Componente de Three.js que permite al usuario rotar, hacer zoom y navegar alrededor de una escena 3D con el ratón. |
| **Blueprint (Flask)** | Mecanismo de Flask para organizar rutas en módulos separados (ej: `volumes_bp`, `chat_bp`). |
| **Debounce** | Técnica de programación que retarda la ejecución de una función hasta que ha pasado un tiempo mínimo sin nuevas llamadas. Se usa en los sliders para no saturar la API. |
| **WebGL** | Web Graphics Library — API JavaScript para renderizado 2D y 3D en el navegador. Requerido por Three.js. |
| **Railway** | Plataforma de deploy en la nube donde corre la aplicación en producción. |

---

*Documento generado el 2026-05-07 — Semillero DSI · Universidad Simón Bolívar*
