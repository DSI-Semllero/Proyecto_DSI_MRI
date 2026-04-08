import json
from flask import Blueprint, jsonify
from api.config import CONFIG_FILE

config_bp = Blueprint("config", __name__)

@config_bp.route("/config", methods=["GET"])
def get_config():
    """Expone la configuración del proyecto de descarga SBD."""
    if not CONFIG_FILE.exists():
        return jsonify({"error": "Archivo de configuración no encontrado."}), 404

    with open(CONFIG_FILE, encoding="utf-8") as f:
        data = json.load(f)

    return jsonify(data)