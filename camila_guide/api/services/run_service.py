import json
from pathlib import Path
from typing import Optional
from api.config import RUNS_DIR

def _parse_run_id(filename: str) -> str:
    """Extrae el ID del run desde el nombre del archivo."""
    return filename.replace("run_", "").replace(".json", "")

def load_all_runs() -> list[dict]:
    """Carga todos los archivos de run y devuelve la lista ordenada por timestamp."""
    if not RUNS_DIR.exists():
        return []

    runs = []
    for run_file in sorted(RUNS_DIR.glob("run_*.json"), reverse=True):
        with open(run_file, encoding="utf-8") as f:
            data = json.load(f)
        run_id = _parse_run_id(run_file.name)
        total = len(data.get("results", []))
        downloaded = sum(1 for r in data.get("results", []) if r.get("status") == "downloaded")
        skipped = sum(1 for r in data.get("results", []) if r.get("status") == "skipped")
        errors = sum(1 for r in data.get("results", []) if r.get("status") == "error")
        runs.append({
            "run_id": run_id,
            "timestamp": data.get("timestamp"),
            "subject": data.get("config", {}).get("subject"),
            "modalities": data.get("config", {}).get("modalities", []),
            "summary": {
                "total": total,
                "downloaded": downloaded,
                "skipped": skipped,
                "errors": errors,
            },
        })
    return runs

def get_run_by_id(run_id: str) -> Optional[dict]:
    """Busca un run por su ID y devuelve todos sus detalles."""
    run_file = RUNS_DIR / f"run_{run_id}.json"
    if not run_file.exists():
        return None

    with open(run_file, encoding="utf-8") as f:
        data = json.load(f)

    total = len(data.get("results", []))
    downloaded = sum(1 for r in data.get("results", []) if r.get("status") == "downloaded")
    skipped = sum(1 for r in data.get("results", []) if r.get("status") == "skipped")
    errors = sum(1 for r in data.get("results", []) if r.get("status") == "error")

    return {
        "run_id": run_id,
        "timestamp": data.get("timestamp"),
        "config": data.get("config"),
        "summary": {
            "total": total,
            "downloaded": downloaded,
            "skipped": skipped,
            "errors": errors,
        },
        "results": data.get("results", []),
    }