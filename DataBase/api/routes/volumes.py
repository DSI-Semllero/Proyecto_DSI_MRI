import io
import gzip
import tempfile
from pathlib import Path

import numpy as np
import nibabel as nib
from PIL import Image
from flask import Blueprint, jsonify, request, send_file
from services.index_service import (
    load_all_volumes,
    get_volume_by_id,
    filter_volumes,
    paginate,
)
from services.file_service import resolve_volume_path

volumes_bp = Blueprint("volumes", __name__)

@volumes_bp.route("/volumes", methods=["GET"])
def list_volumes():
    """Lista volúmenes con filtros opcionales y paginación."""
    class_filter = request.args.get("class")
    modality     = request.args.get("modality")
    noise        = request.args.get("noise")
    rf           = request.args.get("rf")
    page         = int(request.args.get("page", 1))
    page_size    = int(request.args.get("page_size", 20))

    all_volumes = load_all_volumes()
    filtered    = filter_volumes(all_volumes, class_filter, modality, noise, rf)
    items, total = paginate(filtered, page, page_size)

    return jsonify({
        "items": items,
        "pagination": {
            "page":      page,
            "page_size": page_size,
            "total":     total,
        },
        "filters": {
            "class":    class_filter,
            "modality": modality,
            "noise":    noise,
            "rf":       rf,
        },
    })

@volumes_bp.route("/volumes/<volume_id>", methods=["GET"])
def get_volume(volume_id: str):
    """Devuelve el detalle de un volumen por su ID."""
    volume = get_volume_by_id(volume_id)
    if volume is None:
        return jsonify({"error": f"Volumen '{volume_id}' no encontrado."}), 404
    return jsonify(volume)

@volumes_bp.route("/volumes/<volume_id>/download", methods=["GET"])
def download_volume(volume_id: str):
    """Descarga el archivo .mnc.gz de un volumen."""
    path, error = resolve_volume_path(volume_id)
    if error:
        return jsonify({"error": error}), 404
    return send_file(
        path,
        mimetype="application/gzip",
        as_attachment=True,
        download_name=path.name,
    )


@volumes_bp.route("/volumes/<volume_id>/nifti", methods=["GET"])
def download_volume_as_nifti(volume_id: str):
    """Convierte el .mnc.gz a .nii.gz al vuelo y lo envía al cliente."""
    path, error = resolve_volume_path(volume_id)
    if error:
        return jsonify({"error": error}), 404

    nii_path, error = convert_to_nifti(path)
    if error:
        return jsonify({"error": error}), 500

    return send_file(
        nii_path,
        mimetype="application/gzip",
        as_attachment=True,
        download_name=nii_path.name,
    )
