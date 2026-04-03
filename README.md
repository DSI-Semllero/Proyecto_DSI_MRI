# Plataforma Interactiva de BrainWeb

## Tabla de contenido

- [Descripcion del Proyecto](#descripción-del-proyecto)
- [Objetivo General](#objetivo-general)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Inicio rapido](#inicio-rápido)
- [API REST](#api-rest)
  - [Endpoints disponibles](#endpoints-disponibles)
  - [Parametros de filtro](#parámetros-de-filtro-query-string)
  - [Ejemplos con curl](#ejemplos-con-curl)
- [Base de datos de imagenes](#base-de-datos-de-imágenes)
- [Tests](#tests)
- [Guias de desarrollo](#guías-de-desarrollo)
- [Compartir API con otros por internet](#compartir-api-con-otros-por-internet)
- [Glosario](#glosario)
- [Historia de Usuario](#historia-de-usuario)

---

## Descripción del Proyecto

Este proyecto consiste en el desarrollo de una plataforma que permita la gestión interactiva de bases de datos públicas de imágenes de resonancia magnética cerebral, con énfasis en **BrainWeb**.

La necesidad principal del proyecto surge de las características de la **Simulated Brain Database (SBD)**, la cual contiene volúmenes realistas de **MRI** producidos por un simulador. Estos datos pueden ser utilizados por la comunidad de neuroimágenes para evaluar el rendimiento de distintos métodos de análisis de imágenes en un entorno donde la verdad es conocida.

## Objetivo General

Implementar una solución tecnológica que permita la evaluación cuantitativa y cualitativa de algoritmos de procesamiento digital en un entorno controlado.

La plataforma debe permitir:

- Descarga sistematizada de datasets con permisos institucionales.
- Organización del repositorio de imágenes y metadatos.
- Motor de visualización 4D con navegación en plano axial, sagital y coronal.
- Interfaz accesible desde aplicación web o aplicación ejecutable multiplataforma.
- Exploración interactiva de volúmenes cerebrales.

---

## Estructura del repositorio

| Carpeta / Archivo | Descripción |
|---|---|
| [`DataBase/`](DataBase/) | Base de datos completa: API REST, scripts de descarga, datos MRI, metadatos e índice de volúmenes |
| [`DataBase/api/`](DataBase/api/) | API REST Flask — endpoints para listar, consultar y descargar volúmenes MRI |
| [`DataBase/scripts/`](DataBase/scripts/) | Scripts de descarga desde BrainWeb (`download_sbd.py`) y reconstrucción del índice (`rebuild_index.py`) |
| [`DataBase/data/raw/`](DataBase/data/raw/) | Volúmenes MRI descargados (108 archivos `.mnc.gz`), organizados por clase (`normal/`, `ms/`) y modalidad (`T1/`, `T2/`, `PD/`) |
| [`DataBase/data/preview/`](DataBase/data/preview/) | Imágenes de muestra y [catálogo visual de la base de datos](DataBase/data/preview/CATALOGO_IMAGENES.md) |
| [`DataBase/metadata/`](DataBase/metadata/) | Índice de volúmenes (`volumes/index.jsonl`) y logs de ejecución de descargas (`runs/`) |
| [`DataBase/config/`](DataBase/config/) | Configuración de descarga (`download_config.json`): modalidades, niveles de ruido, RF, sujeto |
| [`development_guides/`](development_guides/) | Guías de desarrollo paso a paso para los integrantes del equipo |
| [`glossary.md`](glossary.md) | Glosario de términos de imagenología médica y Git |
| [`CLAUDE.md`](CLAUDE.md) | Guía de contexto para Claude Code |

---

## Inicio rápido

### 1. Instalar dependencias

```bash
pip install -r DataBase/api/requirements.txt
pip install requests    # para el script de descarga
```

### 2. Descargar datos desde BrainWeb

Editar `DataBase/config/download_config.json` para seleccionar el sujeto (`"normal"` o `"ms"`), luego:

```bash
python DataBase/scripts/download_sbd.py
```

### 3. Reconstruir el índice

Si los datos ya están descargados o el índice está desactualizado:

```bash
python DataBase/scripts/rebuild_index.py
```

### 4. Levantar la API

```bash
cd DataBase/api
python app.py
# Corre en http://localhost:5000
```

---

## API REST

### Endpoints disponibles

| Método | Endpoint | Descripción |
|---|---|---|
| `GET` | `/api/volumes` | Lista volúmenes con filtros opcionales y paginación |
| `GET` | `/api/volumes/<volume_id>` | Detalle de un volumen específico |
| `GET` | `/api/volumes/<volume_id>/download` | Descarga el archivo `.mnc.gz` |
| `GET` | `/api/health` | Estado de salud de la API *(pendiente — Camila)* |
| `GET` | `/api/config` | Configuración actual de descarga *(pendiente — Camila)* |
| `GET` | `/api/runs` | Historial de ejecuciones de descarga *(pendiente — Camila)* |
| `GET` | `/api/stats` | Estadísticas de volúmenes por clase/modalidad *(pendiente — Camila)* |

### Parámetros de filtro (query string)

| Parámetro | Valores posibles | Ejemplo |
|---|---|---|
| `class` | `normal`, `ms` | `?class=ms` |
| `modality` | `T1`, `T2`, `PD` | `?modality=T1` |
| `noise` | `0`, `1`, `3`, `5`, `7`, `9` | `?noise=0` |
| `rf` | `0`, `20`, `40` | `?rf=20` |
| `page` | entero >= 1 | `?page=2` |
| `page_size` | entero >= 1 | `?page_size=10` |

### Ejemplos con curl

```bash
# Listar todos los volúmenes T1
curl http://localhost:5000/api/volumes?modality=T1

# Filtrar volúmenes MS con ruido 5%
curl "http://localhost:5000/api/volumes?class=ms&noise=5"

# Detalle de un volumen
curl http://localhost:5000/api/volumes/normal_t1_pn0_rf0

# Descargar un volumen
curl -OJ http://localhost:5000/api/volumes/normal_t1_pn0_rf0/download
```

---

## Base de datos de imágenes

La base de datos contiene **108 volúmenes 3D de MRI cerebral** descargados de [BrainWeb](https://brainweb.bic.mni.mcgill.ca/):

- **2 clases de sujeto**: `normal` (cerebro sano) y `ms` (esclerosis múltiple)
- **3 modalidades**: T1-weighted, T2-weighted, Proton Density
- **6 niveles de ruido**: 0%, 1%, 3%, 5%, 7%, 9%
- **3 niveles de inhomogeneidad RF**: 0%, 20%, 40%

Cada archivo `.mnc.gz` es un volumen de 181 x 217 x 181 voxels (1mm isotrópico) en formato MINC comprimido.

Para ver imágenes de muestra de todas las categorías, comparaciones entre normal y MS, y el efecto del ruido y RF, consultar el **[Catálogo de Imágenes](DataBase/data/preview/CATALOGO_IMAGENES.md)**.

---

## Tests

Tests de integración que validan los endpoints de la API:

```bash
cd DataBase/api
python -m pytest tests/ -v
```

Los tests verifican: listado, paginación, filtros por clase/modalidad/ruido/RF, detalle, descarga, manejo de 404, existencia de los 108 volúmenes en disco, y portabilidad de rutas (sin backslashes ni rutas absolutas).

---

## Guías de desarrollo

Guías paso a paso para los integrantes del equipo:

| Guía | Responsable | Endpoints |
|---|---|---|
| [manuel_guide.md](development_guides/manuel_guide.md) | Manuel — Especialista en Datos y Backend | `/api/volumes`, `/api/volumes/<id>`, `/api/volumes/<id>/download` |
| [camila_guide.md](development_guides/camila_guide.md) | Camila — Endpoints de estado y configuración | `/api/health`, `/api/config`, `/api/runs`, `/api/stats` |

---

## Compartir API con otros por internet

Para que otros miembros del equipo (o cualquier persona) puedan acceder a tu API local sin necesidad de desplegar en un servidor, puedes usar la función integrada **Port Forwarding** de Visual Studio Code.

VS Code permite exponer puertos locales a internet usando los túneles de desarrollo de Microsoft (Dev Tunnels), sin instalar nada extra.

### Pasos

1. Asegúrate de que tu API esté corriendo localmente (`python app.py`).
2. Abre el **panel inferior** de VS Code (donde está la Terminal).
3. Haz clic en la pestaña **"Ports"** (Puertos).
4. Haz clic en **"Forward a Port"** e ingresa el número del puerto donde corre tu API (por defecto `5000`).
5. **Importante:** Por defecto la visibilidad es "Private". Haz clic derecho sobre el puerto y cámbialo a **"Port Visibility > Public"** para que cualquier persona con el link pueda acceder.
6. Copia la URL que aparece en la columna **"Forwarded Address"** y compártela con tu equipo.

Con esa URL pública, cualquier persona puede consumir los endpoints de la API como si estuviera en tu máquina local:

```bash
curl https://tu-url-forwarded.devtunnels.ms/api/volumes?modality=T1
```

---

## Glosario

Consultar el [glosario de términos](glossary.md) para definiciones de conceptos de imagenología médica (MRI, SBD, voxel, planos ortogonales, etc.) y terminología Git.

---

## Historia de Usuario

Como miembro de la comunidad de neuroimágenes, quiero una plataforma de gestión interactiva de BrainWeb para evaluar el rendimiento de diversos métodos de análisis de imágenes en un entorno donde se conoce la verdad absoluta (*truth is known*).
