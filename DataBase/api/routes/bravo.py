"""Endpoint del filtro Bravo sobre los cortes 2D ya existentes.

GET /api/volumes/<volume_id>/slice_bravo?axis=axial&index=90&C=20&iter=5&lam=0.25

Reutiliza el endpoint /slice existente (llamándolo internamente), así que no
depende de cómo esté implementada la extracción del corte.
"""
from flask import Blueprint, Response, current_app, jsonify, request

try:
    from services.bravo_service import apply_bravo_to_png
except ImportError:  # si la app se ejecuta como paquete (api.*)
    from api.services.bravo_service import apply_bravo_to_png

bravo_bp = Blueprint("bravo", __name__)


@bravo_bp.route("/volumes/<volume_id>/slice_bravo", methods=["GET"])
@bravo_bp.route("/volumes/<volume_id>/slice_filtered", methods=["GET"])
def slice_bravo(volume_id):
    axis = request.args.get("axis", "axial")
    index = request.args.get("index", "90")
    try:
        C = float(request.args.get("C", 20))
        n_iter = int(request.args.get("iter", 5))
        lam = float(request.args.get("lam", 0.25))
    except ValueError:
        return jsonify({"error": "Parámetros C, iter y lam deben ser numéricos."}), 400

    # 1) Corte original, con el endpoint que ya tienen
    with current_app.test_client() as client:
        r = client.get(f"/api/volumes/{volume_id}/slice", query_string={"axis": axis, "index": index})
    if r.status_code != 200:
        return Response(r.get_data(), status=r.status_code, mimetype=r.mimetype)

    # 2) Filtro Bravo
    try:
        png = apply_bravo_to_png(r.get_data(), C=C, n_iter=n_iter, lam=lam)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    resp = Response(png, mimetype="image/png")
    resp.headers["Cache-Control"] = "public, max-age=3600"
    return resp
