# 🧠 Guía de desarrollo para Manuel
## API REST · Endpoints de Volúmenes MRI

> **¿Quién eres tú en este proyecto?**
> Eres el **Especialista en Datos y Backend** (Bloque A). Tu trabajo es construir la parte de la API que lee los datos reales del disco, los convierte en respuestas JSON limpias y permite descargar los archivos `.mnc.gz`. Sin tu parte, Jhan no tiene nada que visualizar.

---

## 🖥️ Herramienta de consola — Git Bash

> **Cada vez que veas un bloque de comandos en esta guía, ejecútalo en Git Bash.**
>
> ¿Por qué Git Bash y no PowerShell o el símbolo del sistema?
> - Los comandos de esta guía (`mkdir`, `touch`, `cd`, `curl`, `pip`, `python`) son estándar en Unix/Linux y funcionan igual en Git Bash.
> - PowerShell tiene su propia sintaxis que difiere en varios puntos y puede confundirte.
> - Cuando trabajes en servidores reales (Linux), estos mismos comandos funcionarán sin cambios.
>
> **¿Cómo abrir Git Bash?**
> - Opción 1: `clic derecho` en cualquier carpeta → **"Git Bash Here"** ← la más rápida 🚀
> - Opción 2: Busca **"Git Bash"** en el menú inicio de Windows.
> - Opción 3: Dentro de VS Code, abre la terminal integrada y selecciona **"Git Bash"** en el desplegable de la esquina superior derecha del panel terminal.
>
> ¿No tienes Git instalado? Descárgalo desde [https://git-scm.com](https://git-scm.com) e instálalo con las opciones por defecto.

---

## 🗺️ Qué vas a construir

```text
api/
  app.py              ← punto de entrada de Flask (compartido con Camila)
  config.py           ← rutas base del proyecto
  services/
    index_service.py  ← 🔥 tuyo: lee y normaliza index.jsonl
    file_service.py   ← 🔥 tuyo: resuelve y sirve archivos .mnc.gz
  routes/
    volumes.py        ← 🔥 tuyo: endpoints GET /api/volumes
```

Al final del sprint, el equipo debería poder hacer esto:

```bash
# Listar todos los volúmenes T1
curl http://localhost:5000/api/volumes?modality=T1

# Obtener detalle de un volumen
curl http://localhost:5000/api/volumes/normal_t1_pn0_rf0

# Descargar el archivo
curl -OJ http://localhost:5000/api/volumes/normal_t1_pn0_rf0/download
```

> 🧩 **Concepto nuevo — API REST, endpoint y `curl`**
>
> - **API REST**: es una forma organizada de exponer datos o funciones por HTTP para que otros programas puedan usarlos.
> - **Endpoint**: es una “dirección específica” de la API. Por ejemplo, `/api/volumes` y `/api/volumes/<volume_id>`.
> - **`curl`**: es una herramienta de consola para hacer peticiones HTTP. Te sirve para “hablar” con tu API sin necesidad de frontend.
> - Cuando escribes `curl http://localhost:5000/api/volumes`, le estás diciendo a tu computador: “pídele a mi API la lista de volúmenes”.

---

## 🧰 Paso 0 — Prerequisitos

Antes de escribir código, asegúrate de tener:

> 🖥️ **Abre Git Bash** y ejecuta:

```bash
python --version    # necesitas 3.10 o superior
pip --version
```

Entiende bien los datos que vas a manejar. Abre el archivo del índice en cualquier editor:

```text
project-MRI/DataBase/metadata/volumes/index.jsonl
```

Cada línea es un volumen. Por ejemplo:

```json
{
  "volume_id": "normal_t1_pn0_rf20",
  "class": "normal",
  "modality": "T1",
  "noise": "0",
  "rf": "20",
  "path": "C:\\Users\\manue\\Desktop\\Proyecto MRI\\data\\raw\\normal\\T1\\normal_t1_pn0_rf20.mnc.gz",
  "size_bytes": 8491197
}
```

> 🧩 **Concepto nuevo — JSON, JSONL y RF**
>
> - **JSON**: formato de texto muy usado para intercambiar datos entre programas. Se ve como un diccionario con llaves `{}`.
> - **JSONL** (*JSON Lines*): es un archivo donde **cada línea** es un JSON independiente. Sirve mucho cuando tienes muchos registros, como volúmenes o logs.
> - **`rf`**: en este proyecto representa un parámetro del dataset de resonancia. No necesitas dominar la física detrás de esto ahora mismo; por ahora basta con entender que es una variable más del volumen, igual que `modality` o `noise`.
> - **`volume_id`**: es el identificador único del volumen. Piensa en él como la “cédula” de cada archivo.

> ⚠️ **Ojo con los paths**: el `path` apunta a la máquina de otro compañero (`C:\Users\manue\...`). Tu trabajo incluye resolverlo correctamente en el servidor.

---

## 📁 Paso 1 — Crear la estructura de carpetas

Desde la raíz del repo `project-MRI`, crea esto:

> 🖥️ **Abre Git Bash** dentro de la carpeta `project-MRI` (clic derecho → "Git Bash Here") y ejecuta:

```bash
mkdir -p api/services api/routes
touch api/__init__.py
touch api/services/__init__.py
touch api/routes/__init__.py
```

> 💡 `mkdir -p` crea la carpeta y todas las subcarpetas en un solo comando. `touch` crea archivos vacíos. Ambos son comandos estándar de Git Bash.

---

## 📦 Paso 2 — Instalar dependencias

Crea el archivo `api/requirements.txt`:

```text
flask>=3.0
```

Luego instala:

> 🖥️ **En Git Bash:**

```bash
pip install -r api/requirements.txt
```

> 💡 **Usa la IA aquí**: si nunca has creado un entorno virtual en Python, pregúntale a tu asistente IA: *"¿Cómo creo y activo un entorno virtual en Python en Windows?"* Es una buena práctica que te va a ahorrar problemas.

---

## ⚙️ Paso 3 — `config.py` (rutas base)

Crea `api/config.py`. Este archivo centraliza las rutas para que no las repitas en cada módulo.

```python
from pathlib import Path

# Raíz del proyecto (sube dos niveles desde api/)
BASE_DIR = Path(__file__).resolve().parent.parent / "DataBase"

DATA_DIR     = BASE_DIR / "data" / "raw"
METADATA_DIR = BASE_DIR / "metadata"
INDEX_FILE   = METADATA_DIR / "volumes" / "index.jsonl"
RUNS_DIR     = METADATA_DIR / "runs"
CONFIG_FILE  = BASE_DIR / "config" / "download_config.json"
```

> ⚠️ **Importante**: `BASE_DIR` apunta a la carpeta `DataBase` donde están los archivos reales. Si cambias la estructura de carpetas, solo tienes que actualizar este archivo.

---

## 🗂️ Paso 4 — `services/index_service.py`

Este es el módulo más importante de tu parte. Lee el `index.jsonl`, normaliza los paths y expone funciones que las rutas van a usar.

> 🧩 **Concepto nuevo — servicio**
>
> En backend, un **service** es un archivo o módulo donde pones lógica reutilizable del negocio.
> No responde HTTP directamente; más bien prepara o procesa datos para que luego una ruta (`route`) los entregue.
> En tu caso, `index_service.py` no “habla” con el navegador: organiza datos para que `routes/volumes.py` los use.

```python
import json
from pathlib import Path
from typing import Optional
from config import INDEX_FILE, DATA_DIR


def _normalize_path(raw_path: str) -> str:
    """Convierte la ruta absoluta del índice a una ruta relativa al servidor."""
    # El índice guarda rutas de la máquina de Manuel (C:\Users\manue\...)
    # Las reemplazamos construyendo la ruta correcta desde DATA_DIR
    p = Path(raw_path)
    # Los últimos 3 segmentos son: class/Modality/filename
    # Ejemplo: normal/T1/normal_t1_pn0_rf0.mnc.gz
    try:
        relative = Path(*p.parts[-3:])
        return str(DATA_DIR / relative)
    except Exception:
        return raw_path


def _volume_exists(path: str) -> bool:
    """Verifica si el archivo existe en disco."""
    return Path(path).exists()


def load_all_volumes() -> list[dict]:
    """Carga todos los volúmenes del índice y normaliza sus rutas."""
    volumes = []
    if not INDEX_FILE.exists():
        return volumes

    with open(INDEX_FILE, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            entry = json.loads(line)
            normalized = _normalize_path(entry["path"])
            volumes.append({
                "volume_id":  entry["volume_id"],
                "class":      entry["class"],
                "modality":   entry["modality"],
                "noise":      entry["noise"],
                "rf":         entry["rf"],
                "size_bytes": entry["size_bytes"],
                "path":       normalized,
                "exists":     _volume_exists(normalized),
            })
    return volumes


def get_volume_by_id(volume_id: str) -> Optional[dict]:
    """Busca un volumen por su ID. Devuelve None si no existe."""
    for volume in load_all_volumes():
        if volume["volume_id"] == volume_id:
            return volume
    return None


def filter_volumes(
    volumes: list[dict],
    class_filter: Optional[str] = None,
    modality: Optional[str] = None,
    noise: Optional[str] = None,
    rf: Optional[str] = None,
) -> list[dict]:
    """Filtra la lista de volúmenes por los parámetros indicados."""
    result = volumes
    if class_filter:
        result = [v for v in result if v["class"] == class_filter]
    if modality:
        result = [v for v in result if v["modality"].upper() == modality.upper()]
    if noise:
        result = [v for v in result if v["noise"] == noise]
    if rf:
        result = [v for v in result if v["rf"] == rf]
    return result


def paginate(items: list, page: int, page_size: int) -> tuple[list, int]:
    """Devuelve la página solicitada y el total de items."""
    total = len(items)
    start = (page - 1) * page_size
    end   = start + page_size
    return items[start:end], total
```

> 💡 **Usa la IA aquí**: si no entiendes qué hace `Path(*p.parts[-3:])`, pregúntale a tu asistente: *"¿Qué hace `Path(*p.parts[-3:])` en Python y para qué sirve `parts` en pathlib?"*

---

## 📁 Paso 5 — `services/file_service.py`

Este módulo resuelve la ruta real del archivo en disco y lo valida antes de enviarlo.

```python
from pathlib import Path
from services.index_service import get_volume_by_id


def resolve_volume_path(volume_id: str) -> tuple[Path | None, str | None]:
    """
    Busca un volumen por ID y devuelve su ruta en disco.
    Retorna (path, error_message). Si hay error, path es None.
    """
    volume = get_volume_by_id(volume_id)

    if volume is None:
        return None, f"Volumen '{volume_id}' no encontrado en el índice."

    path = Path(volume["path"])

    if not path.exists():
        return None, f"El archivo existe en el índice pero no está en disco: {path.name}"

    return path, None
```

---

## 🌐 Paso 6 — `routes/volumes.py`

Aquí defines los tres endpoints. Cada función recibe una petición HTTP y devuelve JSON.

> 🧩 **Concepto nuevo — Flask, ruta y `Blueprint`**
>
> - **Flask**: framework de Python para crear APIs y aplicaciones web.
> - **Ruta** (*route*): función que responde cuando alguien visita una URL concreta.
> - **`Blueprint`**: manera de agrupar rutas relacionadas. Te ayuda a que el proyecto no se vuelva un solo archivo gigante.
> - `@volumes_bp.route("/volumes", methods=["GET"])` significa: “cuando llegue una petición `GET` a `/volumes`, ejecuta esta función”.

```python
from flask import Blueprint, jsonify, request, send_file
from services.index_service import (
    load_all_volumes,
    get_volume_by_id,
    filter_volumes,
    paginate,
)
from services.file_service import resolve_volume_path

volumes_bp = Blueprint("volumes", __name__)


@volumes_bp.route("/volumes", methods=["GET"])
def list_volumes():
    """Lista volúmenes con filtros opcionales y paginación."""
    class_filter = request.args.get("class")
    modality     = request.args.get("modality")
    noise        = request.args.get("noise")
    rf           = request.args.get("rf")
    page         = int(request.args.get("page", 1))
    page_size    = int(request.args.get("page_size", 20))

    all_volumes = load_all_volumes()
    filtered    = filter_volumes(all_volumes, class_filter, modality, noise, rf)
    items, total = paginate(filtered, page, page_size)

    return jsonify({
        "items": items,
        "pagination": {
            "page":      page,
            "page_size": page_size,
            "total":     total,
        },
        "filters": {
            "class":    class_filter,
            "modality": modality,
            "noise":    noise,
            "rf":       rf,
        },
    })


@volumes_bp.route("/volumes/<volume_id>", methods=["GET"])
def get_volume(volume_id: str):
    """Devuelve el detalle de un volumen por su ID."""
    volume = get_volume_by_id(volume_id)
    if volume is None:
        return jsonify({"error": f"Volumen '{volume_id}' no encontrado."}), 404
    return jsonify(volume)


@volumes_bp.route("/volumes/<volume_id>/download", methods=["GET"])
def download_volume(volume_id: str):
    """Descarga el archivo .mnc.gz de un volumen."""
    path, error = resolve_volume_path(volume_id)
    if error:
        return jsonify({"error": error}), 404

    return send_file(
        path,
        mimetype="application/gzip",
        as_attachment=True,
        download_name=path.name,
    )
```

---

## 🚀 Paso 7 — `app.py` (punto de entrada compartido)

Crea `api/app.py`. Este archivo lo montan juntos tú y Camila al final, pero puedes dejarlo preparado con solo tus rutas primero:

```python
from flask import Flask
from routes.volumes import volumes_bp

app = Flask(__name__)

app.register_blueprint(volumes_bp, url_prefix="/api")

# Camila va a añadir sus blueprints aquí:
# from routes.health import health_bp
# from routes.config_routes import config_bp
# from routes.runs import runs_bp
# app.register_blueprint(health_bp, url_prefix="/api")
# app.register_blueprint(config_bp, url_prefix="/api")
# app.register_blueprint(runs_bp,   url_prefix="/api")

if __name__ == "__main__":
    app.run(debug=True, port=5000)
```

Para correrlo:

> 🖥️ **En Git Bash:**

```bash
cd api
python app.py
```

---

## 🧪 Paso 8 — Probar que funciona

Abre **otra ventana de Git Bash** mientras la API corre (no cierres la primera) y ejecuta:

> 🖥️ **En la segunda ventana de Git Bash:**

```bash
# ¿La API responde?
curl http://localhost:5000/api/volumes

# ¿Puedo filtrar por modalidad?
curl "http://localhost:5000/api/volumes?modality=T1&noise=0"

# ¿Puedo buscar un volumen específico?
curl http://localhost:5000/api/volumes/normal_t1_pn0_rf0

# ¿Puedo descargarlo?
curl -OJ http://localhost:5000/api/volumes/normal_t1_pn0_rf0/download

# ¿Qué pasa si pido uno que no existe?
curl http://localhost:5000/api/volumes/volumen_que_no_existe
```

> 🧩 **Concepto nuevo — `GET`, query params y `404`**
>
> - **`GET`**: tipo de petición HTTP para **leer** información, no para modificarla.
> - **Query params**: son filtros en la URL. Ejemplo: `?modality=T1&noise=0`.
> - **`404`**: código HTTP que significa “lo que pediste no existe”.
> - Si pruebas un volumen inventado y obtienes `404`, eso no siempre es un error de tu código; puede ser la respuesta correcta.

> 💡 `curl` ya viene incluido en Git Bash, no necesitas instalarlo por separado. Si prefieres algo más visual, pregúntale a tu IA: *"¿Cómo instalo y uso `httpie` en Git Bash para probar APIs REST?"* — es más legible que `curl`.

---

## ✅ Definition of Done — ¿cuándo está lista tu parte?

Cuando puedas marcar todo esto:

- [ ] `GET /api/volumes` devuelve JSON con todos los volúmenes disponibles.
- [ ] `GET /api/volumes?modality=T1` devuelve solo los T1.
- [ ] `GET /api/volumes?class=normal&noise=3&rf=20` filtra correctamente.
- [ ] La paginación funciona con `page` y `page_size`.
- [ ] `GET /api/volumes/normal_t1_pn0_rf0` devuelve el detalle del volumen.
- [ ] `GET /api/volumes/normal_t1_pn0_rf0/download` descarga el archivo.
- [ ] Un volumen que no existe devuelve `404` con mensaje de error.
- [ ] Los `path` en la respuesta son rutas del servidor, no rutas de otra máquina.
- [ ] El campo `exists` en cada volumen indica si el archivo realmente está en disco.

---

## 🤖 Dónde te conviene usar la IA

| Tarea | Qué pedirle |
|-------|-------------|
| Entender `pathlib` | *"Explícame cómo funciona `Path.parts` en Python con ejemplos"* |
| Entender `jsonl` | *"¿Qué es el formato JSON Lines y cómo se lee línea a línea en Python?"* |
| Depurar errores de Flask | Pega el traceback completo y pregunta: *"¿Qué significa este error en Flask?"* |
| Mejorar el filtrado | *"¿Cómo haría un filtro case-insensitive sobre una lista de dicts en Python?"* |
| Entender `send_file` | *"¿Cómo funciona `send_file` en Flask para descargar archivos binarios?"* |
| Escribir tests | *"¿Cómo escribo un test para un endpoint Flask que devuelve JSON?"* |
| Git Bash | *"¿Cuáles son los comandos básicos de Git Bash que debo saber para trabajar con proyectos Python?"* |

> 🚨 **Regla de oro con la IA**: nunca copies código sin entenderlo. Si la IA te da un fragmento, pídele que te lo explique línea a línea antes de pegarlo. Tu código tiene que ser tuyo.

---

## 📌 Notas finales

- **Comunícate con Camila**: ella va a hacer `GET /api/stats` que necesita leer el mismo índice que tú. Si cambias la estructura de `load_all_volumes()`, avísale.
- **El downloader tiene un bug**: la función `build_filename` siempre pone el prefijo `normal_` incluso cuando el sujeto es `ms`. Cuando empieces a trabajar con datos `ms`, revisa ese script y arréglalo.
- **No expongas rutas absolutas en las respuestas JSON**: el campo `path` en la respuesta debe ser la ruta relativa o solo el nombre del archivo, no una ruta de sistema operativo completa.
