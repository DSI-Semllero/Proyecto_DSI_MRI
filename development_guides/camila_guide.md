# 🌟 Guía de desarrollo para Camila
## API REST · Endpoints de Configuración, Ejecuciones y Estadísticas

> **¡Bienvenida al backend del proyecto MRI!** 🎉
> Esta guía está hecha especialmente para ti. No se asume que ya sabes Flask ni que has construido una API antes. Vamos paso a paso, sin saltar nada.
>
> **¿Qué vas a construir?** Los endpoints que le dicen al mundo qué contiene esta base de datos, cómo está configurada y qué tan bien está funcionando el sistema. Son los cimientos informativos de la API.

---

## 🖥️ Herramienta de consola — Git Bash

> **Cada vez que veas un bloque de comandos en esta guía, ejecútalo en Git Bash.**
>
> ¿Por qué Git Bash y no PowerShell?
> - Los comandos de esta guía (`mkdir`, `touch`, `cd`, `curl`, `pip`, `python`) son los mismos que usan los desarrolladores en servidores Linux del mundo real.
> - En Git Bash funcionan igual que en Linux/Mac, sin tener que aprender sintaxis especial de Windows.
> - Te preparas para trabajar en cualquier entorno profesional desde ahora.
>
> **¿Cómo abrir Git Bash?**
> - Opción 1: `clic derecho` en la carpeta del proyecto → **"Git Bash Here"** ← la más rápida 🚀
> - Opción 2: Busca **"Git Bash"** en el menú inicio de Windows.
> - Opción 3: En VS Code, abre la terminal integrada (`Ctrl + ñ`) y selecciona **"Git Bash"** en el desplegable de la esquina superior derecha del panel terminal.
>
> ¿No tienes Git instalado? Descárgalo desde [https://git-scm.com](https://git-scm.com) e instálalo con las opciones por defecto.

---

## 🗺️ Tu mapa del tesoro

Esto es lo que vas a dejar construido al final:

```text
api/
  services/
    run_service.py      ← 🔥 tuyo: lee los archivos de metadata/runs/
  routes/
    health.py           ← 🔥 tuyo: GET /api/health
    config_routes.py    ← 🔥 tuyo: GET /api/config
    runs.py             ← 🔥 tuyo: GET /api/runs  y  GET /api/runs/<run_id>
    stats.py            ← 🔥 tuyo: GET /api/stats
```

Cuando esté listo, cualquiera del equipo podrá hacer cosas como estas (**desde Git Bash**):

```bash
# ¿La API está viva?
curl http://localhost:5000/api/health

# ¿Qué modalidades tiene el proyecto?
curl http://localhost:5000/api/config

# ¿Cuántos volúmenes hay por modalidad?
curl http://localhost:5000/api/stats

# ¿Qué descargas se han ejecutado?
curl http://localhost:5000/api/runs

# ¿Qué pasó en una ejecución específica?
curl http://localhost:5000/api/runs/20260324_214125
```

> 🧩 **Concepto nuevo — API REST, endpoint y `curl`**
>
> - **API REST**: forma de exponer información por HTTP para que otros sistemas la consulten.
> - **Endpoint**: dirección concreta de una API. Por ejemplo, `/api/health` o `/api/runs`.
> - **`curl`**: programa de consola para enviar peticiones HTTP sin necesitar una página web.
> - En esta guía, `curl` te ayuda a verificar que tu backend realmente responde.

---

## 🧠 Entendiendo los datos que vas a usar

Antes de escribir código, repasa los archivos que vas a leer.

### 1. `DataBase/config/download_config.json`

```json
{
  "modalities": ["T1", "T2", "PD"],
  "noise_levels": ["0", "1", "3", "5", "7", "9"],
  "rf_levels": ["0", "20", "40"],
  "slice_thickness": ["1mm"],
  "format": "mnc.gz",
  "target_dir": "data/raw",
  "metadata_dir": "metadata",
  "overwrite": false,
  "subject": "ms"
}
```

Este archivo es la configuración del proyecto. La API lo va a exponer para que el frontend sepa qué opciones existen.

> 🧩 **Concepto nuevo — configuración**
>
> Un archivo de **configuración** guarda decisiones del proyecto que cambian con facilidad, como modalidades, niveles de ruido o rutas.
> La idea es evitar “quemar” esos valores dentro del código.
> Así, si mañana cambian las modalidades o agregan otra carpeta, no tienes que reescribir media aplicación.

### 2. `DataBase/metadata/runs/run_20260324_214125.json`

```json
{
  "timestamp": "2026-03-24T21:41:25.215428",
  "config": { ... },
  "results": [
    {
      "filename": "normal_t1_pn0_rf0.mnc.gz",
      "modality": "T1",
      "noise": "0",
      "rf": "0",
      "dest": "...",
      "status": "downloaded",
      "size_bytes": 8385523,
      "error": null
    }
  ]
}
```

Cada archivo `run_*.json` es el registro de una ejecución del script de descarga. Hay 14 en total en el proyecto ahora mismo.

> 🧩 **Concepto nuevo — log, run y metadata**
>
> - **Run**: una ejecución completa del script de descarga.
> - **Log / registro**: evidencia de lo que pasó durante esa ejecución.
> - **Metadata / metadatos**: datos que describen otros datos. Aquí, por ejemplo: fecha, modalidad, errores, tamaño del archivo y estado.

### 3. `DataBase/metadata/volumes/index.jsonl`

Cada línea es un volumen descargado exitosamente. Las estadísticas las calculas leyendo este archivo.

> 🧩 **Concepto nuevo — JSONL e índice**
>
> - **JSONL** (*JSON Lines*): archivo donde cada línea es un JSON independiente.
> - **Índice**: catálogo resumido que te dice qué existe, sin tener que abrir archivo por archivo.
> - En este proyecto, `index.jsonl` es como el inventario rápido de la base de datos.

---

## 📁 Paso 1 — Crear los archivos base

Primero verifica que ya exista la estructura que creó Manuel. Si no:

> 🖥️ **Abre Git Bash** dentro de la carpeta `project-MRI` (clic derecho → "Git Bash Here") y ejecuta:

```bash
mkdir -p api/services api/routes
touch api/__init__.py
touch api/services/__init__.py
touch api/routes/__init__.py
```

> 💡 `mkdir -p` crea la carpeta y todas las subcarpetas en un solo comando. `touch` crea archivos vacíos. Esto funciona directamente en Git Bash, sin necesidad de PowerShell.

Asegúrate de tener `api/config.py` (lo hace Manuel o lo hacen juntos):

```python
from pathlib import Path

BASE_DIR     = Path(__file__).resolve().parent.parent / "DataBase"
DATA_DIR     = BASE_DIR / "data" / "raw"
METADATA_DIR = BASE_DIR / "metadata"
INDEX_FILE   = METADATA_DIR / "volumes" / "index.jsonl"
RUNS_DIR     = METADATA_DIR / "runs"
CONFIG_FILE  = BASE_DIR / "config" / "download_config.json"
```

---

## 📦 Paso 2 — Instalar Flask

Si no está instalado:

> 🖥️ **En Git Bash:**

```bash
pip install flask
```

O con el archivo de requerimientos:

```bash
pip install -r api/requirements.txt
```

> 💡 **Usa la IA aquí**: si no sabes qué es un entorno virtual o por qué es importante, pregúntale a tu IA: *"¿Qué es un entorno virtual en Python y cómo lo creo en Windows paso a paso?"* Te va a ahorrar problemas más adelante.

---

## 🏥 Paso 3 — `routes/health.py`

Empecemos por lo más simple: un endpoint que dice si la API está viva y si los archivos críticos están en su lugar.

> 🧩 **Concepto nuevo — health check**
>
> Un **health check** es una revisión rápida para saber si un sistema está sano.
> No responde con datos del negocio, sino con señales como:
> - si el servidor está corriendo,
> - si los archivos necesarios existen,
> - y si la aplicación puede seguir trabajando normalmente.

```python
from flask import Blueprint, jsonify
from pathlib import Path
from config import INDEX_FILE, RUNS_DIR, CONFIG_FILE

health_bp = Blueprint("health", __name__)


@health_bp.route("/health", methods=["GET"])
def health_check():
    """Verifica que la API y los archivos críticos estén disponibles."""
    checks = {
        "index_file":  INDEX_FILE.exists(),
        "runs_folder": RUNS_DIR.exists(),
        "config_file": CONFIG_FILE.exists(),
    }
    all_ok = all(checks.values())

    return jsonify({
        "status":  "ok" if all_ok else "degraded",
        "checks":  checks,
    }), 200 if all_ok else 503
```

### ¿Cómo probarlo?

> 🖥️ **En Git Bash**, corre la API en una ventana y abre **otra ventana de Git Bash** para probar:

```bash
# Primera ventana — dentro de la carpeta api/
python app.py

# Segunda ventana — para probar
curl http://localhost:5000/api/health
```

Respuesta esperada:

```json
{
  "status": "ok",
  "checks": {
    "index_file": true,
    "runs_folder": true,
    "config_file": true
  }
}
```

> 💡 **Nota**: el código `503` es un código HTTP que significa "servicio no disponible". Cuando un archivo no está, la API responde con ese código para avisar que algo está mal. Aprende los códigos HTTP más comunes, son fundamentales en cualquier API.

> 🧩 **Concepto nuevo — códigos HTTP**
>
> Los **códigos HTTP** son números que resumen qué pasó en una petición:
> - **`200`**: todo salió bien.
> - **`404`**: lo que pediste no existe.
> - **`503`**: el servicio está vivo, pero no está listo para responder correctamente.
> Aprender a leer estos números te ahorra mucho tiempo depurando.

---

## ⚙️ Paso 4 — `routes/config_routes.py`

Este endpoint lee y expone el archivo de configuración. Sin tocar nada, solo mostrarlo limpio.

> 🧩 **Concepto nuevo — `GET`**
>
> **`GET`** es el tipo de petición HTTP que se usa para **leer** información.
> No debería cambiar datos ni borrar cosas.
> Por eso casi todos tus endpoints en esta fase usan `GET`.

```python
import json
from flask import Blueprint, jsonify
from config import CONFIG_FILE

config_bp = Blueprint("config", __name__)


@config_bp.route("/config", methods=["GET"])
def get_config():
    """Expone la configuración del proyecto de descarga SBD."""
    if not CONFIG_FILE.exists():
        return jsonify({"error": "Archivo de configuración no encontrado."}), 404

    with open(CONFIG_FILE, encoding="utf-8") as f:
        data = json.load(f)

    return jsonify(data)
```

### Pruébalo:

> 🖥️ **En Git Bash** (segunda ventana, con la API corriendo):

```bash
curl http://localhost:5000/api/config
```

Respuesta esperada:

```json
{
  "modalities": ["T1", "T2", "PD"],
  "noise_levels": ["0", "1", "3", "5", "7", "9"],
  "rf_levels": ["0", "20", "40"],
  "slice_thickness": ["1mm"],
  "format": "mnc.gz",
  ...
}
```

---

## 📋 Paso 5 — `services/run_service.py`

Antes de crear las rutas de runs, necesitas un servicio que lea los archivos de la carpeta `metadata/runs/`.

> 🧩 **Concepto nuevo — service y `glob()`**
>
> - Un **service** es una capa donde agrupas lógica reutilizable.
> - **`glob()`** sirve para buscar archivos por patrón. Por ejemplo, `run_*.json` significa: “todos los archivos que empiecen por `run_` y terminen en `.json`”.
> - Esto te evita escribir manualmente el nombre de cada archivo.

```python
import json
from pathlib import Path
from typing import Optional
from config import RUNS_DIR


def _parse_run_id(filename: str) -> str:
    """Extrae el ID del run desde el nombre del archivo. Ejemplo: 'run_20260324_214125.json' → '20260324_214125'."""
    return filename.replace("run_", "").replace(".json", "")


def load_all_runs() -> list[dict]:
    """Carga todos los archivos de run y devuelve la lista ordenada por timestamp (más reciente primero)."""
    if not RUNS_DIR.exists():
        return []

    runs = []
    for run_file in sorted(RUNS_DIR.glob("run_*.json"), reverse=True):
        with open(run_file, encoding="utf-8") as f:
            data = json.load(f)

        run_id        = _parse_run_id(run_file.name)
        total         = len(data.get("results", []))
        downloaded    = sum(1 for r in data.get("results", []) if r.get("status") == "downloaded")
        skipped       = sum(1 for r in data.get("results", []) if r.get("status") == "skipped")
        errors        = sum(1 for r in data.get("results", []) if r.get("status") == "error")

        runs.append({
            "run_id":     run_id,
            "timestamp":  data.get("timestamp"),
            "subject":    data.get("config", {}).get("subject"),
            "modalities": data.get("config", {}).get("modalities", []),
            "summary": {
                "total":      total,
                "downloaded": downloaded,
                "skipped":    skipped,
                "errors":     errors,
            },
        })

    return runs


def get_run_by_id(run_id: str) -> Optional[dict]:
    """Busca un run por su ID y devuelve todos sus detalles. Devuelve None si no existe."""
    run_file = RUNS_DIR / f"run_{run_id}.json"

    if not run_file.exists():
        return None

    with open(run_file, encoding="utf-8") as f:
        data = json.load(f)

    total      = len(data.get("results", []))
    downloaded = sum(1 for r in data.get("results", []) if r.get("status") == "downloaded")
    skipped    = sum(1 for r in data.get("results", []) if r.get("status") == "skipped")
    errors     = sum(1 for r in data.get("results", []) if r.get("status") == "error")

    return {
        "run_id":    run_id,
        "timestamp": data.get("timestamp"),
        "config":    data.get("config"),
        "summary": {
            "total":      total,
            "downloaded": downloaded,
            "skipped":    skipped,
            "errors":     errors,
        },
        "results": data.get("results", []),
    }
```

> 💡 **Usa la IA aquí**: si no entiendes cómo funciona `glob("run_*.json")`, pregúntale: *"¿Qué hace `Path.glob` en Python y qué es el patrón `*.json`?"*

---

## 📜 Paso 6 — `routes/runs.py`

Ahora conecta el servicio que creaste con los endpoints HTTP:

> 🧩 **Concepto nuevo — `Blueprint`**
>
> Un **`Blueprint`** en Flask es una forma de agrupar rutas relacionadas.
> Piensa en él como una carpeta lógica dentro del backend:
> - `health_bp` para salud,
> - `runs_bp` para ejecuciones,
> - `stats_bp` para estadísticas.
> Esto hace el proyecto más ordenado y menos confuso.

```python
from flask import Blueprint, jsonify
from services.run_service import load_all_runs, get_run_by_id

runs_bp = Blueprint("runs", __name__)


@runs_bp.route("/runs", methods=["GET"])
def list_runs():
    """Lista todas las ejecuciones del downloader, más recientes primero."""
    runs = load_all_runs()
    return jsonify({
        "total": len(runs),
        "runs":  runs,
    })


@runs_bp.route("/runs/<run_id>", methods=["GET"])
def get_run(run_id: str):
    """Devuelve el detalle completo de una ejecución."""
    run = get_run_by_id(run_id)
    if run is None:
        return jsonify({"error": f"Run '{run_id}' no encontrado."}), 404
    return jsonify(run)
```

### Pruébalo:

> 🖥️ **En Git Bash** (segunda ventana):

```bash
# Listar todos
curl http://localhost:5000/api/runs

# Ver uno específico (usa un ID real de tu carpeta runs/)
curl http://localhost:5000/api/runs/20260324_214125
```

---

## 📊 Paso 7 — `routes/stats.py`

Este es tu endpoint más interesante. Lee el `index.jsonl` y calcula conteos por cada dimensión.

> 🧩 **Concepto nuevo — estadísticas y `Counter`**
>
> - Una **estadística** aquí no es una fórmula compleja; muchas veces basta con contar.
> - `Counter` es una herramienta de Python que te ayuda a llevar esos conteos automáticamente.
> - Si encuentra `T1` muchas veces, va sumando; si encuentra `PD`, también.
> Es ideal para resumir datasets sin complicarte.

```python
import json
from collections import Counter
from flask import Blueprint, jsonify
from config import INDEX_FILE

stats_bp = Blueprint("stats", __name__)


@stats_bp.route("/stats", methods=["GET"])
def get_stats():
    """Calcula y devuelve estadísticas de los volúmenes disponibles."""
    if not INDEX_FILE.exists():
        return jsonify({"error": "Índice de volúmenes no encontrado."}), 404

    classes    = Counter()
    modalities = Counter()
    noise_lvls = Counter()
    rf_lvls    = Counter()
    total      = 0

    with open(INDEX_FILE, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            entry = json.loads(line)
            total += 1
            classes[entry.get("class", "unknown")]    += 1
            modalities[entry.get("modality", "unknown")] += 1
            noise_lvls[entry.get("noise", "unknown")]  += 1
            rf_lvls[entry.get("rf", "unknown")]        += 1

    return jsonify({
        "total_volumes": total,
        "classes":       dict(classes),
        "modalities":    dict(modalities),
        "noise_levels":  dict(noise_lvls),
        "rf_levels":     dict(rf_lvls),
    })
```

### Respuesta esperada:

```json
{
  "total_volumes": 54,
  "classes":       { "normal": 54 },
  "modalities":    { "T1": 18, "T2": 18, "PD": 18 },
  "noise_levels":  { "0": 9, "1": 9, "3": 9, "5": 9, "7": 9, "9": 9 },
  "rf_levels":     { "0": 18, "20": 18, "40": 18 }
}
```

> 💡 **Usa la IA aquí**: `Counter` es una estructura de datos muy útil. Pregúntale a tu IA: *"¿Para qué sirve `Counter` de `collections` en Python y cómo funciona con `+=`?"*

---

## 🚀 Paso 8 — Armar el `app.py` completo

Cuando tengas todos tus endpoints listos, habla con Manuel para integrar el `app.py` conjunto:

```python
from flask import Flask
from routes.health import health_bp
from routes.config_routes import config_bp
from routes.runs import runs_bp
from routes.stats import stats_bp
from routes.volumes import volumes_bp       # los de Manuel

app = Flask(__name__)

app.register_blueprint(health_bp,  url_prefix="/api")
app.register_blueprint(config_bp,  url_prefix="/api")
app.register_blueprint(runs_bp,    url_prefix="/api")
app.register_blueprint(stats_bp,   url_prefix="/api")
app.register_blueprint(volumes_bp, url_prefix="/api")

if __name__ == "__main__":
    app.run(debug=True, port=5000)
```

Para correr:

> 🖥️ **En Git Bash:**

```bash
cd api
python app.py
```

---

## 🧪 Paso 9 — Probar todos tus endpoints

Con la API corriendo en una ventana de Git Bash, abre **otra ventana de Git Bash** y prueba uno por uno:

> 🖥️ **En la segunda ventana de Git Bash:**

```bash
# 1. Salud del sistema
curl http://localhost:5000/api/health

# 2. Configuración
curl http://localhost:5000/api/config

# 3. Estadísticas
curl http://localhost:5000/api/stats

# 4. Lista de ejecuciones
curl http://localhost:5000/api/runs

# 5. Detalle de un run (reemplaza con un ID real tuyo)
curl http://localhost:5000/api/runs/20260324_214125

# 6. Run que no existe → debe devolver 404
curl http://localhost:5000/api/runs/run_inexistente
```

> 💡 `curl` ya viene incluido en Git Bash, no necesitas instalarlo por separado. Si por alguna razón no funciona, pregúntale a tu IA: *"¿Cómo verifico que curl está disponible en Git Bash y cómo probar una API REST desde Python con `requests`?"*

---

## ✅ Definition of Done — ¿cuándo está lista tu parte?

Cuando puedas marcar todo esto:

- [ ] `GET /api/health` devuelve `"status": "ok"` cuando los archivos están disponibles.
- [ ] `GET /api/health` devuelve `"status": "degraded"` si algún archivo falta.
- [ ] `GET /api/config` devuelve las modalidades, niveles de ruido y RF del proyecto.
- [ ] `GET /api/runs` devuelve la lista de ejecuciones con resumen de resultados.
- [ ] `GET /api/runs/<run_id>` devuelve el detalle completo de esa ejecución.
- [ ] Un `run_id` inexistente devuelve `404` con mensaje de error.
- [ ] `GET /api/stats` devuelve el total de volúmenes y conteos por cada dimensión.
- [ ] Las estadísticas coinciden con lo que hay realmente en el `index.jsonl`.

---

## 🤖 Dónde te conviene usar la IA

| Tarea | Qué pedirle |
|-------|-------------|
| Entender `Counter` | *"Explícame `collections.Counter` en Python con ejemplos simples"* |
| Entender `glob` | *"¿Cómo uso `Path.glob` para listar archivos con un patrón en Python?"* |
| Entender códigos HTTP | *"¿Cuáles son los códigos HTTP más comunes y qué significa cada uno?"* |
| Entender `Blueprint` de Flask | *"¿Para qué sirven los Blueprints en Flask y cómo se usan?"* |
| Depurar errores | Pega el mensaje de error completo y pregunta: *"¿Qué significa este error?"* |
| Mejorar tus endpoints | *"¿Cómo puedo agregar manejo de errores global en Flask para que todos los errores devuelvan JSON?"* |
| Escribir tests | *"¿Cómo escribo un test sencillo para un endpoint Flask usando pytest?"* |
| Git Bash | *"¿Cuáles son los comandos básicos de Git Bash que necesito saber para trabajar con proyectos Python en Windows?"* |

> 🚨 **Regla de oro con la IA**: la IA es como un tutor disponible 24/7. Úsala para entender, no para copiar sin leer. Si te da código, pídele que lo explique antes de usarlo. Así aprendes el doble.

---

## 📌 Notas finales

- **Habla con Manuel**: el endpoint `GET /api/stats` lee el mismo `index.jsonl` que él usa. Si alguno de los dos cambia el formato del índice, el otro se entera.
- **Los runs tienen rutas de otra máquina**: el campo `dest` dentro de `results` apunta a `C:\Users\manue\...`. Para la API no expongas esas rutas directas, solo el nombre del archivo es suficiente.
- **No hay datos `ms` todavía**: la carpeta `data/raw/ms` no existe en esta copia del repo. Tus estadísticas van a mostrar solo `"normal": 54` por ahora, y está bien. El código ya está preparado para cuando lleguen los datos `ms`.
- **Esto es solo el comienzo**: cuando termines esta fase, tienes las bases para construir cosas mucho más complejas. Cada endpoint que construiste aquí es el patrón base de cualquier API del mundo real.

---

> 🎓 **Reflexión final**: construir un API REST es básicamente aprender a "hablar" entre sistemas. Cuando entiendas este proyecto, vas a poder entender cualquier backend de cualquier aplicación web. ¡Eso es un superpoder! 💪
