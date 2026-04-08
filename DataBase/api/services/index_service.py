import json
from pathlib import Path
from typing import Optional
from config import INDEX_FILE, DATA_DIR


def _normalize_path(raw_path: str) -> str:
    """
    Convierte cualquier formato de ruta del índice en una ruta absoluta local.

    Soporta:
      - Relativa portable: "normal/T1/file.mnc.gz"       (formato nuevo)
      - Absoluta Linux:    "/media/.../normal/T1/file.mnc.gz"
      - Absoluta Windows:  "C:\\Users\\...\\normal\\T1\\file.mnc.gz"

    Retorna ruta absoluta bajo DATA_DIR.
    """
    normalized = raw_path.replace("\\", "/")
    parts = [p for p in normalized.split("/") if p]

    # Los últimos 3 segmentos siempre son: class / modality / filename
    if len(parts) >= 3:
        relative = "/".join(parts[-3:])
    else:
        relative = "/".join(parts)

    return str(DATA_DIR / Path(relative))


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
            abs_path = _normalize_path(entry["path"])
            volumes.append({
                "volume_id":  entry["volume_id"],
                "class":      entry["class"],
                "modality":   entry["modality"],
                "noise":      entry["noise"],
                "rf":         entry["rf"],
                "size_bytes": entry["size_bytes"],
<<<<<<< HEAD
                "path":       str(Path(*Path(normalized).parts[-3:])),  # relativa para JSON
                "full_path":  normalized,                               # absoluta para disco
                "exists":     _volume_exists(normalized),
=======
                "path":      str(Path(abs_path).relative_to(DATA_DIR)),
                "exists":    _volume_exists(abs_path),
>>>>>>> 7629fa21ab85f8099724cf0d74ad5ea12e1f3c64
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
    end = start + page_size
    return items[start:end], total
