import os
import json
import requests
from datetime import datetime
from pathlib import Path

# ── Cargar configuración ──────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config" / "download_config.json"

with open(CONFIG_PATH) as f:
    config = json.load(f)

TARGET_DIR   = BASE_DIR / config["target_dir"]
METADATA_DIR = BASE_DIR / config["metadata_dir"]
OVERWRITE    = config["overwrite"]

BASE_URL = "https://brainweb.bic.mni.mcgill.ca/cgi/brainweb1"

# ── Mapeo de parámetros que BrainWeb espera en el POST ────────────────────────
MODALITY_ALIAS = {
    "T1": "normal_t1",
    "T2": "normal_t2",
    "PD": "normal_pd",
}

def build_post_payload(modality: str, noise: str, rf: str) -> dict:
    """Construye el payload exacto que BrainWeb espera en el formulario."""
    return {
        "from_select":    "1",
        "modality_value": modality.upper(),
        "slice_value":    "1mm",
        "noise_value":    f"pn{noise}",
        "field_value":    f"rf{rf}",
        "download":       "[Download]",
    }
def build_download_payload(modality: str, noise: str, rf: str) -> dict:
    """Segundo POST — descarga directa sin datos del usuario."""
    return {
        "do_download_alias": f"{modality.upper()} ICBM normal 1mm pn{noise} rf{rf}",
        "format_value":      "minc",
        "zip_value":         "gnuzip",
        "who_name":          "",
        "who_institution":   "",
        "who_email":         "",
        "who_contribute":    "",
        "who_how":           "",
        "submit_now":        "Start download!",
    }

def build_filename(modality: str, noise: str, rf: str) -> str:
    return f"normal_{modality.lower()}_pn{noise}_rf{rf}.mnc.gz"

def download_volume(modality: str, noise: str, rf: str, dest_path: Path) -> dict:
    """Descarga un volumen via sesión GET+POST y retorna un dict con el resultado."""
    payload  = build_post_payload(modality, noise, rf)
    filename = build_filename(modality, noise, rf)

    result = {
        "filename":   filename,
        "modality":   modality,
        "noise":      noise,
        "rf":         rf,
        "dest":       str(dest_path),
        "status":     None,
        "size_bytes": None,
        "error":      None,
    }

    if dest_path.exists() and not OVERWRITE:
        print(f"  [SKIP] Ya existe: {dest_path.name}")
        result["status"]     = "skipped"
        result["size_bytes"] = dest_path.stat().st_size
        return result

    try:
        session = requests.Session()
        session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://brainweb.bic.mni.mcgill.ca/cgi/brainweb1",
        "Accept": "application/octet-stream,*/*"
            })

        # Paso 1: GET para obtener cookies de sesión
        print(f"  [SESSION] Iniciando sesión en BrainWeb...")
        session.get(BASE_URL, timeout=30)

        # Paso 2: POST con la sesión activa
        print(f"  [POST] {BASE_URL} → {filename}")
        response = session.post(BASE_URL, data=payload, timeout=120)
        response.raise_for_status()

        content_type = response.headers.get("Content-Type", "")
        if "text/html" in content_type:
            download_payload = build_download_payload(modality, noise, rf)
            print(f"  [STEP2] Enviando segundo POST...")
            response = session.post(BASE_URL, data=download_payload, timeout=120)
            response.raise_for_status()
            content_type = response.headers.get("Content-Type", "")
            if "text/html" in content_type:
                print("  [HTML2]", response.text[:500])
                raise ValueError("BrainWeb devolvió HTML en el segundo POST.")

        dest_path.parent.mkdir(parents=True, exist_ok=True)
        with open(dest_path, "wb") as f:
            f.write(response.content)

        size = dest_path.stat().st_size
        if size < 1000:
            # Mostrar qué dice el archivo para depurar
            with open(dest_path, "rb") as f:
                contenido = f.read()
            dest_path.unlink()
            raise ValueError(f"Archivo muy pequeño ({size} bytes). Respuesta: {contenido}")

        print(f"  [OK]  {dest_path.name} — {size / 1024:.1f} KB")
        result["status"]     = "downloaded"
        result["size_bytes"] = size

    except Exception as e:
        print(f"  [ERR] {filename} → {e}")
        result["status"] = "error"
        result["error"]  = str(e)
        if dest_path.exists():
            dest_path.unlink()

    return result

def save_run_metadata(run_results: list):
    runs_dir = METADATA_DIR / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_file  = runs_dir / f"run_{timestamp}.json"
    run_data  = {
        "timestamp": datetime.now().isoformat(),
        "config":    config,
        "results":   run_results,
    }
    with open(run_file, "w") as f:
        json.dump(run_data, f, indent=2)
    print(f"\n[META] Registro guardado en: {run_file.name}")

def update_volume_index(run_results: list):
    volumes_dir = METADATA_DIR / "volumes"
    volumes_dir.mkdir(parents=True, exist_ok=True)
    index_file = volumes_dir / "index.jsonl"
    with open(index_file, "a") as f:
        for r in run_results:
            if r["status"] == "downloaded":
                entry = {
                    "volume_id": build_filename(r["modality"], r["noise"], r["rf"]).replace(".mnc.gz", ""),
                    "class":     config["subject"],
                    "modality":  r["modality"],
                    "noise":     r["noise"],
                    "rf":        r["rf"],
                    "path":      r["dest"],
                    "size_bytes": r["size_bytes"],
                }
                f.write(json.dumps(entry) + "\n")
    print(f"[META] Índice actualizado: {index_file}")

# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    print("=" * 55)
    print("  BrainWeb SBD — Script de descarga")
    print(f"  Sujeto : {config['subject']}")
    print(f"  Config : {CONFIG_PATH}")
    print("=" * 55)

    run_results = []

    for modality in config["modalities"]:
        for noise in config["noise_levels"]:
            for rf in config["rf_levels"]:
                filename = build_filename(modality, noise, rf)
                dest     = TARGET_DIR / config["subject"] / modality / filename
                print(f"\n→ {modality} | noise={noise}% | rf={rf}%")
                result = download_volume(modality, noise, rf, dest)
                run_results.append(result)

    save_run_metadata(run_results)
    update_volume_index(run_results)

    total      = len(run_results)
    downloaded = sum(1 for r in run_results if r["status"] == "downloaded")
    skipped    = sum(1 for r in run_results if r["status"] == "skipped")
    errors     = sum(1 for r in run_results if r["status"] == "error")

    print("\n" + "=" * 55)
    print(f"  Total: {total} | OK: {downloaded} | Skip: {skipped} | Error: {errors}")
    print("=" * 55)

if __name__ == "__main__":
    main()