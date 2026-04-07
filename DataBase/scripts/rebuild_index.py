#!/usr/bin/env python3
"""
Reconstruye index.jsonl escaneando los archivos en disco.

Genera rutas relativas portables (forward slashes) para que el índice
funcione tanto en Windows como en Linux.

Uso:
    python DataBase/scripts/rebuild_index.py
"""
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "raw"
INDEX_FILE = BASE_DIR / "metadata" / "volumes" / "index.jsonl"


def parse_filename(filename: str) -> dict | None:
    """Extrae metadatos del nombre de archivo, e.g. 'normal_t1_pn0_rf0.mnc.gz'."""
    stem = filename.replace(".mnc.gz", "")
    parts = stem.split("_")
    if len(parts) != 4:
        return None
    return {
        "volume_id": stem,
        "class":     parts[0],
        "modality":  parts[1].upper(),
        "noise":     parts[2].replace("pn", ""),
        "rf":        parts[3].replace("rf", ""),
    }


def main():
    INDEX_FILE.parent.mkdir(parents=True, exist_ok=True)
    entries = []

    for class_dir in sorted(DATA_DIR.iterdir()):
        if not class_dir.is_dir():
            continue
        for mod_dir in sorted(class_dir.iterdir()):
            if not mod_dir.is_dir():
                continue
            for filepath in sorted(mod_dir.glob("*.mnc.gz")):
                meta = parse_filename(filepath.name)
                if meta is None:
                    print(f"  SKIP (nombre no reconocido): {filepath.name}")
                    continue
                meta["path"] = filepath.relative_to(DATA_DIR).as_posix()
                meta["size_bytes"] = filepath.stat().st_size
                entries.append(meta)

    with open(INDEX_FILE, "w", encoding="utf-8") as f:
        for entry in entries:
            f.write(json.dumps(entry) + "\n")

    print(f"Wrote {len(entries)} entries to {INDEX_FILE}")


if __name__ == "__main__":
    main()
