from pathlib import Path
from config import DATA_DIR
from services.index_service import get_volume_by_id


def resolve_volume_path(volume_id: str) -> tuple[Path | None, str | None]:
    """
    Busca un volumen por ID y devuelve su ruta absoluta en disco.
    Retorna (path, error_message). Si hay error, path es None.
    """
    volume = get_volume_by_id(volume_id)
    if volume is None:
        return None, f"Volumen '{volume_id}' no encontrado en el índice."

    path = DATA_DIR / volume["path"]
    if not path.exists():
        return None, f"El archivo existe en el índice pero no está en disco: {path.name}"

    return path, None
