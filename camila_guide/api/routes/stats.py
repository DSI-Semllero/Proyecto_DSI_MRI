import json
from collections import Counter
from flask import Blueprint, jsonify
from api.config import INDEX_FILE

stats_bp = Blueprint("stats", __name__)

@stats_bp.route("/stats", methods=["GET"])
def get_stats():
    """Calcula y devuelve estadísticas de los volúmenes disponibles."""
    if not INDEX_FILE.exists():
        return jsonify({"error": "Índice de volúmenes no encontrado."}), 404

    classes = Counter()
    modalities = Counter()
    noise_lvls = Counter()
    rf_lvls = Counter()
    total = 0

    with open(INDEX_FILE, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            entry = json.loads(line)
            total += 1
            classes[entry.get("class", "unknown")] += 1
            modalities[entry.get("modality", "unknown")] += 1
            noise_lvls[entry.get("noise", "unknown")] += 1
            rf_lvls[entry.get("rf", "unknown")] += 1

    return jsonify({
        "total_volumes": total,
        "classes": dict(classes),
        "modalities": dict(modalities),
        "noise_levels": dict(noise_lvls),
        "rf_levels": dict(rf_lvls),
    })