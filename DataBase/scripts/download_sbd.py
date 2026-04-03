import os
import json
import requests
import time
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

# ── BrainWeb usa endpoints y alias distintos según el sujeto ─────────────────
# Normal: POST /cgi/brainweb1, alias "T1 ICBM normal 1mm pn0 rf0"
# MS:     POST /cgi/brainweb2, alias "T1 AI msles2 1mm pn0 rf0"
SUBJECT_CONFIG = {
    "normal": {
        "url":      "https://brainweb.bic.mni.mcgill.ca/cgi/brainweb1",
        "protocol": "ICBM",
        "phantom":  "normal",
    },
    "ms": {
        "url":      "https://brainweb.bic.mni.mcgill.ca/cgi/brainweb2",
        "protocol": "AI",
        "phantom":  "msles2",
    },
}

def log(icon: str, msg: str):
    """Imprime un mensaje con timestamp."""
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"  [{ts}] {icon} {msg}")

def build_post_payload(modality: str, noise: str, rf: str) -> dict:
    """Construye el payload del primer POST (selección de volumen)."""
    return {
        "from_select":    "1",
        "modality_value": modality.upper(),
        "slice_value":    "1mm",
        "noise_value":    f"pn{noise}",
        "field_value":    f"rf{rf}",
        "download":       "[Download]",
    }

def build_download_payload(subject: str, modality: str, noise: str, rf: str) -> dict:
    """Segundo POST — descarga directa del volumen."""
    sc = SUBJECT_CONFIG[subject]
    alias = f"{modality.upper()} {sc['protocol']} {sc['phantom']} 1mm pn{noise} rf{rf}"
    return {
        "do_download_alias": alias,
        "format_value":      "minc",
        "zip_value":         "gnuzip",
        "who_name":          "",
        "who_institution":   "",
        "who_email":         "",
        "download_for_real": "[Start download!]",
    }

def build_filename(subject: str, modality: str, noise: str, rf: str) -> str:
    return f"{subject}_{modality.lower()}_pn{noise}_rf{rf}.mnc.gz"

def download_volume(subject: str, modality: str, noise: str, rf: str, dest_path: Path) -> dict:
    """Descarga un volumen via sesión GET+POST y retorna un dict con el resultado."""
    sc = SUBJECT_CONFIG[subject]
    base_url = sc["url"]
    payload  = build_post_payload(modality, noise, rf)
    filename = build_filename(subject, modality, noise, rf)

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
        size = dest_path.stat().st_size
        log("⏭️ ", f"SKIP  {filename} (ya existe, {size / 1024 / 1024:.1f} MB)")
        result["status"]     = "skipped"
        result["size_bytes"] = size
        return result

    try:
        session = requests.Session()
        session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
            "Referer": base_url,
            "Accept": "application/octet-stream,*/*"
        })

        # Paso 1: GET para obtener cookies de sesión
        log("🔗", f"Conectando a {base_url}...")
        t0 = time.time()
        session.get(base_url, timeout=30)

        # Paso 2: primer POST (selección)
        log("📡", f"POST1 modality={modality} noise=pn{noise} rf=rf{rf}")
        response = session.post(base_url, data=payload, timeout=120)
        response.raise_for_status()

        content_type = response.headers.get("Content-Type", "")
        if "text/html" in content_type:
            download_payload = build_download_payload(subject, modality, noise, rf)
            log("📡", f"POST2 alias='{download_payload['do_download_alias']}'")
            response = session.post(base_url, data=download_payload, timeout=120)
            response.raise_for_status()
            content_type = response.headers.get("Content-Type", "")
            if "text/html" in content_type:
                snippet = response.text[:300].replace("\n", " ")
                log("⚠️ ", f"BrainWeb devolvió HTML: {snippet}")
                raise ValueError("BrainWeb devolvió HTML en el segundo POST.")

        dest_path.parent.mkdir(parents=True, exist_ok=True)
        with open(dest_path, "wb") as f:
            f.write(response.content)

        size = dest_path.stat().st_size
        elapsed = time.time() - t0

        if size < 1000:
            with open(dest_path, "rb") as f:
                contenido = f.read()
            dest_path.unlink()
            raise ValueError(f"Archivo muy pequeño ({size} bytes). Respuesta: {contenido}")

        log("✅", f"OK    {filename} — {size / 1024 / 1024:.1f} MB en {elapsed:.1f}s")
        result["status"]     = "downloaded"
        result["size_bytes"] = size

    except Exception as e:
        log("❌", f"ERROR {filename} — {e}")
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
    log("💾", f"Metadata guardada en: {run_file.name}")

def update_volume_index(run_results: list):
    volumes_dir = METADATA_DIR / "volumes"
    volumes_dir.mkdir(parents=True, exist_ok=True)
    index_file = volumes_dir / "index.jsonl"
    new_entries = 0
    with open(index_file, "a") as f:
        for r in run_results:
            if r["status"] in ("downloaded", "skipped"):
                entry = {
                    "volume_id": build_filename(config["subject"], r["modality"], r["noise"], r["rf"]).replace(".mnc.gz", ""),
                    "class":     config["subject"],
                    "modality":  r["modality"],
                    "noise":     r["noise"],
                    "rf":        r["rf"],
                    "path":      Path(r["dest"]).relative_to(TARGET_DIR).as_posix(),
                    "size_bytes": r["size_bytes"],
                }
                f.write(json.dumps(entry) + "\n")
                new_entries += 1
    log("📋", f"Índice actualizado: +{new_entries} entradas en {index_file.name}")

# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    subject = config["subject"]
    sc = SUBJECT_CONFIG[subject]
    total_combos = len(config["modalities"]) * len(config["noise_levels"]) * len(config["rf_levels"])

    print()
    print("=" * 60)
    print("  BrainWeb SBD — Script de descarga")
    print(f"  Sujeto      : {subject}")
    print(f"  Endpoint    : {sc['url']}")
    print(f"  Alias       : {sc['protocol']} {sc['phantom']}")
    print(f"  Modalidades : {', '.join(config['modalities'])}")
    print(f"  Ruido (pn)  : {', '.join(config['noise_levels'])}")
    print(f"  RF          : {', '.join(config['rf_levels'])}")
    print(f"  Volúmenes   : {total_combos}")
    print(f"  Destino     : {TARGET_DIR / subject}")
    print(f"  Overwrite   : {OVERWRITE}")
    print("=" * 60)

    run_results = []
    start_time = time.time()
    counter = 0

    for modality in config["modalities"]:
        mod_count = len(config["noise_levels"]) * len(config["rf_levels"])
        print(f"\n{'─' * 60}")
        print(f"  📂 Modalidad: {modality} ({mod_count} volúmenes)")
        print(f"{'─' * 60}")

        for noise in config["noise_levels"]:
            for rf in config["rf_levels"]:
                counter += 1
                filename = build_filename(subject, modality, noise, rf)
                dest     = TARGET_DIR / subject / modality / filename
                print(f"\n  [{counter}/{total_combos}] {subject} | {modality} | noise={noise}% | rf={rf}%")
                result = download_volume(subject, modality, noise, rf, dest)
                run_results.append(result)

    save_run_metadata(run_results)
    update_volume_index(run_results)

    elapsed = time.time() - start_time
    downloaded = sum(1 for r in run_results if r["status"] == "downloaded")
    skipped    = sum(1 for r in run_results if r["status"] == "skipped")
    errors     = sum(1 for r in run_results if r["status"] == "error")
    total_mb   = sum(r["size_bytes"] for r in run_results if r["size_bytes"]) / 1024 / 1024

    print()
    print("=" * 60)
    print("  RESUMEN FINAL")
    print(f"  Total      : {len(run_results)} volúmenes")
    print(f"  Descargados: {downloaded}")
    print(f"  Omitidos   : {skipped}")
    print(f"  Errores    : {errors}")
    print(f"  Tamaño     : {total_mb:.1f} MB")
    print(f"  Tiempo     : {elapsed:.0f}s ({elapsed/60:.1f} min)")
    print("=" * 60)

    if errors > 0:
        print("\n  ⚠️  Volúmenes con error:")
        for r in run_results:
            if r["status"] == "error":
                print(f"    - {r['filename']}: {r['error']}")

if __name__ == "__main__":
    main()
