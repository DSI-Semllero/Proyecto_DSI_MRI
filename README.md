# 🧠 Plataforma Interactiva de BrainWeb

> Gestión, descarga y visualización de imágenes de resonancia magnética cerebral desde [BrainWeb](https://brainweb.bic.mni.mcgill.ca/).

---

## 📑 Tabla de contenido

- [🔬 Descripción del Proyecto](#-descripción-del-proyecto)
- [🎯 Objetivo General](#-objetivo-general)
- [📁 Estructura del repositorio](#-estructura-del-repositorio)
- [🚀 Inicio rápido](#-inicio-rápido)
  - [🐧 Linux](#-linux)
  - [🪟 Windows (Git Bash)](#-windows-git-bash)
- [🖥️ Frontend (React + Vite)](#️-frontend-react--vite)
- [🌐 API REST](#-api-rest)
  - [📋 Endpoints disponibles](#-endpoints-disponibles)
  - [🔎 Parámetros de filtro](#-parámetros-de-filtro-query-string)
  - [💻 Ejemplos con curl](#-ejemplos-con-curl)
- [🧲 Base de datos de imágenes](#-base-de-datos-de-imágenes)
- [✅ Tests](#-tests)
- [👩‍💻 Guías de desarrollo](#-guías-de-desarrollo)
- [🌍 Compartir API con otros por internet](#-compartir-api-con-otros-por-internet)
- [📖 Glosario](#-glosario)
- [👤 Historia de Usuario](#-historia-de-usuario)

---

## 🔬 Descripción del Proyecto

Este proyecto consiste en el desarrollo de una plataforma que permita la gestión interactiva de bases de datos públicas de imágenes de resonancia magnética cerebral, con énfasis en **BrainWeb**.

La necesidad principal del proyecto surge de las características de la **Simulated Brain Database (SBD)**, la cual contiene volúmenes realistas de **MRI** producidos por un simulador. Estos datos pueden ser utilizados por la comunidad de neuroimágenes para evaluar el rendimiento de distintos métodos de análisis de imágenes en un entorno donde la verdad es conocida.

---

## 🎯 Objetivo General

Implementar una solución tecnológica que permita la evaluación cuantitativa y cualitativa de algoritmos de procesamiento digital en un entorno controlado.

La plataforma debe permitir:

- 📥 Descarga sistematizada de datasets con permisos institucionales.
- 🗂️ Organización del repositorio de imágenes y metadatos.
- 🖥️ Motor de visualización 4D con navegación en plano axial, sagital y coronal.
- 🌐 Interfaz accesible desde aplicación web o aplicación ejecutable multiplataforma.
- 🔍 Exploración interactiva de volúmenes cerebrales.

---

## 📁 Estructura del repositorio

| Carpeta / Archivo | Descripción |
|---|---|
| 🗄️ [`DataBase/`](DataBase/) | Base de datos completa: API REST, scripts de descarga, datos MRI, metadatos e índice de volúmenes |
| ⚡ [`DataBase/api/`](DataBase/api/) | API REST Flask — endpoints para listar, consultar y descargar volúmenes MRI |
| 🔧 [`DataBase/scripts/`](DataBase/scripts/) | Scripts de descarga desde BrainWeb (`download_sbd.py`) y reconstrucción del índice (`rebuild_index.py`) |
| 🧲 [`DataBase/data/raw/`](DataBase/data/raw/) | Volúmenes MRI descargados (108 archivos `.mnc.gz`), organizados por clase y modalidad |
| 🖼️ [`DataBase/data/preview/`](DataBase/data/preview/) | Imágenes de muestra y [📄 catálogo visual de la base de datos](DataBase/data/preview/CATALOGO_IMAGENES.md) |
| 📊 [`DataBase/metadata/`](DataBase/metadata/) | Índice de volúmenes (`index.jsonl`) y logs de ejecución de descargas |
| ⚙️ [`DataBase/config/`](DataBase/config/) | Configuración de descarga (`download_config.json`): modalidades, ruido, RF, sujeto |
| 🎨 [`frontend/`](frontend/) | Frontend React + Vite — visor MRI de 3 planos ortogonales y demo de consumo de API |
| 📘 [`development_guides/`](development_guides/) | Guías de desarrollo paso a paso para los integrantes del equipo |
| 📖 [`glossary.md`](glossary.md) | Glosario de términos de imagenología médica y Git |
| 🤖 [`CLAUDE.md`](CLAUDE.md) | Guía de contexto para Claude Code |

---

## 🚀 Inicio rápido

### 🐧 Linux

```bash
# 1. Clonar el repositorio
git clone https://github.com/tu-usuario/project-MRI.git
cd project-MRI

# 2. Crear entorno virtual e instalar dependencias del backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r DataBase/api/requirements.txt
pip install requests    # para el script de descarga

# 3. (Opcional) Descargar datos desde BrainWeb si no están en el repo
#    Editar DataBase/config/download_config.json para elegir sujeto ("normal" o "ms")
python DataBase/scripts/download_sbd.py

# 4. Reconstruir el índice (si los datos están desactualizados)
python DataBase/scripts/rebuild_index.py

# 5. Levantar la API
cd DataBase/api
python app.py
# 🟢 Backend corriendo en http://localhost:5000

# 6. (En otra terminal) Instalar y levantar el frontend
cd frontend
npm install
node node_modules/vite/bin/vite.js
# 🟢 Frontend corriendo en http://localhost:5173
#    Demo de consumo de API en http://localhost:5173/demo
```

> **Nota Linux:** Si el repo está en una partición NTFS, `npm run dev` puede fallar por permisos. Usar `node node_modules/vite/bin/vite.js` en su lugar.

### 🪟 Windows (Git Bash)

```bash
# 1. Clonar el repositorio
git clone https://github.com/tu-usuario/project-MRI.git
cd project-MRI

# 2. Crear entorno virtual e instalar dependencias del backend
python -m venv .venv
source .venv/Scripts/activate
pip install -r DataBase/api/requirements.txt
pip install requests    # para el script de descarga

# 3. (Opcional) Descargar datos desde BrainWeb si no están en el repo
#    Editar DataBase/config/download_config.json para elegir sujeto ("normal" o "ms")
python DataBase/scripts/download_sbd.py

# 4. Reconstruir el índice (si los datos están desactualizados)
python DataBase/scripts/rebuild_index.py

# 5. Levantar la API
cd DataBase/api
python app.py
# 🟢 Backend corriendo en http://localhost:5000

# 6. (En otra terminal Git Bash) Instalar y levantar el frontend
cd frontend
npm install
npm run dev
# 🟢 Frontend corriendo en http://localhost:5173
#    Demo de consumo de API en http://localhost:5173/demo
```

### 5️⃣ Probar manualmente con curl

Con la API corriendo, abre otra terminal y prueba los endpoints. Aquí van ejemplos reales con las respuestas que deberías obtener:

**📂 Listar volúmenes MS de modalidad T2 sin ruido:**

```bash
curl "http://localhost:5000/api/volumes?class=ms&modality=T2&noise=0"
```

```json
{
  "filters": { "class": "ms", "modality": "T2", "noise": "0", "rf": null },
  "items": [
    {
      "volume_id": "ms_t2_pn0_rf0",
      "class": "ms",
      "modality": "T2",
      "noise": "0",
      "rf": "0",
      "path": "ms/T2/ms_t2_pn0_rf0.mnc.gz",
      "size_bytes": 9430768,
      "exists": true
    },
    {
      "volume_id": "ms_t2_pn0_rf20",
      "class": "ms",
      "modality": "T2",
      "noise": "0",
      "rf": "20",
      "path": "ms/T2/ms_t2_pn0_rf20.mnc.gz",
      "size_bytes": 9513596,
      "exists": true
    },
    {
      "volume_id": "ms_t2_pn0_rf40",
      "class": "ms",
      "modality": "T2",
      "noise": "0",
      "rf": "40",
      "path": "ms/T2/ms_t2_pn0_rf40.mnc.gz",
      "size_bytes": 9510887,
      "exists": true
    }
  ],
  "pagination": { "page": 1, "page_size": 20, "total": 3 }
}
```

**🔍 Ver detalle de un volumen específico:**

```bash
curl http://localhost:5000/api/volumes/ms_t2_pn0_rf0
```

```json
{
  "volume_id": "ms_t2_pn0_rf0",
  "class": "ms",
  "modality": "T2",
  "noise": "0",
  "rf": "0",
  "path": "ms/T2/ms_t2_pn0_rf0.mnc.gz",
  "size_bytes": 9430768,
  "exists": true
}
```

**💾 Descargar un volumen (~9 MB):**

```bash
curl -OJ http://localhost:5000/api/volumes/ms_t2_pn0_rf0/download
# Descarga: ms_t2_pn0_rf0.mnc.gz (9.4 MB)
```

**❌ Consultar un volumen que no existe (retorna 404):**

```bash
curl http://localhost:5000/api/volumes/inexistente_xyz
```

```json
{
  "error": "Volumen 'inexistente_xyz' no encontrado."
}
```

---

## 🖥️ Frontend (React + Vite)

El frontend está en [`frontend/`](frontend/) y contiene:

| Componente | Descripción |
|---|---|
| `MRIViewer.jsx` | Visor 3D que descarga un volumen NIfTI, lo descomprime en el navegador con `nifti-reader-js` y renderiza 3 planos ortogonales en `<canvas>` |
| `DemoApiViewer.jsx` | Demo sencillo que consume la API real: lista volúmenes del endpoint `/api/volumes`, y al seleccionar uno muestra los 3 cortes como `<img>` consumiendo `/api/volumes/{id}/slice` |

**Rutas del frontend:**

| URL | Qué muestra |
|---|---|
| `http://localhost:5173/` | Visor MRI original (NIfTI externo de demo) |
| `http://localhost:5173/demo` | Demo que consume la API real del proyecto |

El proxy de Vite redirige `/api/*` al backend Flask en `localhost:5000` automáticamente.

---

## 🌐 API REST

### 📋 Endpoints disponibles

| Método | Endpoint | Descripción | Estado |
|---|---|---|---|
| `GET` | `/api/volumes` | Lista volúmenes con filtros opcionales y paginación | ✅ Implementado |
| `GET` | `/api/volumes/<volume_id>` | Detalle de un volumen específico | ✅ Implementado |
| `GET` | `/api/volumes/<volume_id>/download` | Descarga el archivo `.mnc.gz` | ✅ Implementado |
| `GET` | `/api/volumes/<volume_id>/nifti` | Convierte `.mnc.gz` a `.nii.gz` al vuelo y lo descarga | ✅ Implementado |
| `GET` | `/api/volumes/<volume_id>/slice` | Devuelve un corte 2D como imagen PNG | ✅ Implementado |
| `GET` | `/api/health` | Estado de salud de la API | 🔜 Pendiente — Camila |
| `GET` | `/api/config` | Configuración actual de descarga | 🔜 Pendiente — Camila |
| `GET` | `/api/runs` | Historial de ejecuciones de descarga | 🔜 Pendiente — Camila |
| `GET` | `/api/stats` | Estadísticas de volúmenes por clase/modalidad | 🔜 Pendiente — Camila |

### 🔎 Parámetros de filtro (query string)

| Parámetro | Valores posibles | Ejemplo |
|---|---|---|
| `class` | `normal`, `ms` | `?class=ms` |
| `modality` | `T1`, `T2`, `PD` | `?modality=T1` |
| `noise` | `0`, `1`, `3`, `5`, `7`, `9` | `?noise=0` |
| `rf` | `0`, `20`, `40` | `?rf=20` |
| `page` | entero >= 1 | `?page=2` |
| `page_size` | entero >= 1 | `?page_size=10` |

**Parámetros del endpoint `/slice`:**

| Parámetro | Valores posibles | Default | Ejemplo |
|---|---|---|---|
| `axis` | `axial`, `sagital`, `coronal` | `axial` | `?axis=sagital` |
| `index` | entero (0 a dim-1) | mitad del eje | `?index=90` |
| `filter` | `none`, `f1`, `f2`, `f3`, `f4` | `none` | `?filter=f1` |
| `C` | float `(0, 255]` | según filtro (`12`, `36`, `26`, `20`) | `?filter=f2&C=36` |
| `iter` | entero `0..50` | `5` | `?filter=f4&iter=5` |
| `lam` | float `(0, 0.25]` | `0.25` | `?filter=f1&lam=0.25` |

### 🧪 Filtros de Difusión Anisotrópica (Perona–Malik 2D)

La plataforma implementa los **4 operadores de conductancia** sobre los cortes 2D normalizados en `[0, 255]` siguiendo el esquema explícito de 4 vecinos ($I^{n+1} = I^n + \lambda \sum_{p \in \{N,S,E,W\}} c(|\nabla_p I|, C)\nabla_p I$):

| Filtro | Operador y Ecuación $c(x, C)$ | Responsable | Archivos en el Repositorio | Parámetros Default |
|---|---|---|---|---|
| **`f1`** | **Lorentzian (Perona–Malik 1)**<br>$c_1(x, C) = \frac{1}{1 + (x/C)^2}$ | **Jhan Solano** | `DataBase/api/services/lorentzian_service.py`<br>`DataBase/api/tests/test_lorentzian_filter.py` | `C = 12.0` · `iter = 5` · `lam = 0.25` |
| **`f2`** | **Leclerc / Gaussiano (Perona–Malik 2)**<br>$c_2(x, C) = \exp\left(-(x/C)^2\right)$ | **Camila Roa Yañez** | `DataBase/api/services/leclerc_service.py`<br>`DataBase/api/tests/test_leclerc_filter.py` | `C = 36.0` · `iter = 5` · `lam = 0.25` |
| **`f3`** | **Vera / Exponential Swish**<br>$c_3(x, C) = \frac{1}{1 + \exp(x/C)} = 0.5(1 - \tanh(\frac{x}{2C}))$ | **Santiago Rendón** | `DataBase/api/services/filter_service.py` | `C = 26.0` · `iter = 5` · `lam = 0.25` |
| **`f4`** | **Bravo (Operador Propuesto)**<br>$c_4(x, C) = \frac{1}{1 + \exp(x/C)/C}$ | **Daniel Rodríguez** | `DataBase/api/services/bravo_service.py`<br>`DataBase/api/routes/bravo.py` | `C = 20.0` · `iter = 5` · `lam = 0.25` |
| **UX/UI & API** | **Integración unificada en `/slice` y Visor Comparativo Lado a Lado 2D/3D** | **Manuel Marciales** | `DataBase/api/routes/volumes.py`<br>`frontend/src/MainViewer.jsx` | Comparación en vivo Original vs. Filtrado |

### 💻 Ejemplos con curl

```bash
# 📂 Listar todos los volúmenes T1
curl http://localhost:5000/api/volumes?modality=T1

# 🔬 Filtrar volúmenes MS con ruido 5%
curl "http://localhost:5000/api/volumes?class=ms&noise=5"

# 📄 Detalle de un volumen
curl http://localhost:5000/api/volumes/normal_t1_pn0_rf0

# 💾 Descargar un volumen (.mnc.gz original)
curl -OJ http://localhost:5000/api/volumes/normal_t1_pn0_rf0/download

# 🔄 Descargar convertido a NIfTI (.nii.gz)
curl -OJ http://localhost:5000/api/volumes/normal_t1_pn0_rf0/nifti

# 🖼️ Ver un corte axial como imagen PNG (se abre en el navegador)
# http://localhost:5000/api/volumes/normal_t1_pn0_rf0/slice?axis=axial&index=90

# 🖼️ Descargar un corte sagital como PNG
curl -o corte_sagital.png "http://localhost:5000/api/volumes/normal_t1_pn0_rf0/slice?axis=sagital"
```

---

## 🧲 Base de datos de imágenes

La base de datos contiene **108 volúmenes 3D de MRI cerebral** descargados de [BrainWeb](https://brainweb.bic.mni.mcgill.ca/):

| Dimensión | Valores |
|---|---|
| 🧑‍⚕️ **Clases de sujeto** | `normal` (cerebro sano) · `ms` (esclerosis múltiple) |
| 🔊 **Modalidades** | T1-weighted · T2-weighted · Proton Density |
| 📶 **Niveles de ruido** | 0% · 1% · 3% · 5% · 7% · 9% |
| 📡 **Inhomogeneidad RF** | 0% · 20% · 40% |

Cada archivo `.mnc.gz` es un volumen de **181 × 217 × 181 voxels** (1mm isotrópico) en formato MINC comprimido.

> 🖼️ Para ver imágenes de muestra de todas las categorías, comparaciones entre normal y MS, y el efecto del ruido y RF, consultar el **[📄 Catálogo de Imágenes](DataBase/data/preview/CATALOGO_IMAGENES.md)**.

---

## ✅ Tests

Tests de integración que validan los endpoints de la API:

```bash
cd DataBase/api
python -m pytest tests/ -v
```

| Test | Qué valida |
|---|---|
| `test_list_volumes` | Listado retorna 108 volúmenes |
| `test_list_volumes_pagination` | Paginación correcta |
| `test_filter_by_class` | Filtro por clase (54 MS) |
| `test_filter_by_modality` | Filtro por modalidad (36 T1) |
| `test_filter_combined` | Filtros combinados |
| `test_get_volume_detail` | Detalle con `exists: true` |
| `test_get_volume_not_found` | 404 para ID inexistente |
| `test_download_volume` | Descarga archivo > 1MB |
| `test_download_volume_not_found` | 404 en descarga inexistente |
| `test_all_volumes_exist_on_disk` | 108/108 archivos en disco |
| `test_paths_are_portable` | Sin `\`, `C:` ni rutas absolutas |

---

## 👩‍💻 Guías de desarrollo

Guías paso a paso para los integrantes del equipo:

| Guía | Responsable | Endpoints |
|---|---|---|
| 📘 [manuel_guide.md](development_guides/manuel_guide.md) | **Manuel** — Especialista en Datos y Backend | `/api/volumes`, `/api/volumes/<id>`, `/api/volumes/<id>/download` |
| 📗 [camila_guide.md](development_guides/camila_guide.md) | **Camila** — Endpoints de estado y configuración | `/api/health`, `/api/config`, `/api/runs`, `/api/stats` |
| 📙 Frontend | **Jhan** — Visualización MRI (React + Vite) | Visor 3 planos ortogonales, demo de consumo de API |

---

## 🌍 Compartir API con otros por internet

Para que otros miembros del equipo (o cualquier persona) puedan acceder a tu API local **sin necesidad de desplegar en un servidor**, puedes usar la función integrada **Port Forwarding** de Visual Studio Code.

> 💡 VS Code permite exponer puertos locales a internet usando los **túneles de desarrollo de Microsoft** (Dev Tunnels), sin instalar nada extra.

### Pasos

1. ▶️ Asegúrate de que tu API esté corriendo localmente (`python app.py`).
2. 📺 Abre el **panel inferior** de VS Code (donde está la Terminal).
3. 🔌 Haz clic en la pestaña **"Ports"** (Puertos).
4. ➕ Haz clic en **"Forward a Port"** e ingresa el puerto de tu API (por defecto `5000`).
5. ⚠️ **Importante:** Por defecto la visibilidad es "Private". Haz clic derecho sobre el puerto y cámbialo a **"Port Visibility > Public"** para que cualquier persona con el link pueda acceder.
6. 📋 Copia la URL que aparece en la columna **"Forwarded Address"** y compártela con tu equipo.

Con esa URL pública, cualquier persona puede consumir los endpoints:

```bash
curl https://tu-url-forwarded.devtunnels.ms/api/volumes?modality=T1
```

---

## 📖 Glosario

Consultar el [📖 glosario de términos](glossary.md) para definiciones de conceptos de imagenología médica (MRI, SBD, voxel, planos ortogonales, etc.) y terminología Git.

---

## 👤 Historia de Usuario

> *Como miembro de la comunidad de neuroimágenes, quiero una plataforma de gestión interactiva de BrainWeb para evaluar el rendimiento de diversos métodos de análisis de imágenes en un entorno donde se conoce la verdad absoluta (truth is known).*
