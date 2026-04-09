import os
from pathlib import Path

# Raíz del proyecto (sube dos niveles desde api/)
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("DATA_DIR", str(BASE_DIR / "data" / "raw")))
METADATA_DIR = BASE_DIR / "metadata"
INDEX_FILE = METADATA_DIR / "volumes" / "index.jsonl"
RUNS_DIR = METADATA_DIR / "runs"
CONFIG_FILE = BASE_DIR / "config" / "download_config.json"