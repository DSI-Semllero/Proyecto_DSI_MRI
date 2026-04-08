from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent / "DataBase"
DATA_DIR = BASE_DIR / "data" / "raw"

METADATA_DIR = BASE_DIR / "metadata"
INDEX_FILE = METADATA_DIR / "volumes" / "index.jsonl"
RUNS_DIR = METADATA_DIR / "runs"
CONFIG_FILE = BASE_DIR / "config" / "download_config.json"