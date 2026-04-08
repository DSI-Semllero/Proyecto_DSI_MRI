from flask import Blueprint, jsonify
from api.config import INDEX_FILE, RUNS_DIR, CONFIG_FILE
health_bp = Blueprint("health", __name__)

@health_bp.route("/health", methods=["GET"])
def health_check():
    checks = {
        "index_file": INDEX_FILE.exists(),
        "runs_folder": RUNS_DIR.exists(),
        "config_file": CONFIG_FILE.exists(),
    }

    all_ok = all(checks.values())

    return jsonify({
        "status": "ok" if all_ok else "degraded",
        "checks": checks
    }), 200 if all_ok else 503
    
