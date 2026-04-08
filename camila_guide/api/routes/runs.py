from flask import Blueprint, jsonify
from api.services.run_service import load_all_runs, get_run_by_id

runs_bp = Blueprint("runs", __name__)

@runs_bp.route("/runs", methods=["GET"])
def list_runs():
    runs = load_all_runs()
    return jsonify({"runs": runs}), 200

@runs_bp.route("/runs/<run_id>", methods=["GET"])
def get_run(run_id):
    run = get_run_by_id(run_id)
    if run is None:
        return jsonify({"error": "Run no encontrado."}), 404
    return jsonify(run), 200
