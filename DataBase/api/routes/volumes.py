import io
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
from services.file_service import resolve_volume_path, convert_to_nifti
from services.filter_service import FILTERS, apply_filter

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


@volumes_bp.route("/volumes/<volume_id>/slice", methods=["GET"])
def get_volume_slice(volume_id: str):
    """
    Devuelve un corte 2D del volumen como imagen PNG.

    Query params:
      axis   = axial | sagital | coronal  (default: axial)
      index  = número de corte (default: mitad del eje)
      filter = none | f3  (default: none)
      C      = umbral del filtro, entre 0 y 255 (opcional, solo con filter != none)

    Ejemplo: GET /api/volumes/normal_t1_pn0_rf0/slice?axis=axial&index=90
    """
    path, error = resolve_volume_path(volume_id)
    if error:
        return jsonify({"error": error}), 404

    axis = request.args.get("axis", "axial")
    if axis not in ("axial", "sagital", "coronal"):
        return jsonify({"error": "axis debe ser: axial, sagital o coronal"}), 400

    filter_id = request.args.get("filter", "none")
    if filter_id != "none" and filter_id not in FILTERS:
        return jsonify({"error": f"filter debe ser: none o {', '.join(FILTERS)}"}), 400
    C = None
    if "C" in request.args:
        try:
            C = float(request.args["C"])
        except ValueError:
            return jsonify({"error": "C debe ser un número"}), 400
        if not (0 < C <= 255):
            return jsonify({"error": "C debe estar entre 0 y 255"}), 400

    img = nib.load(str(path))
    data = img.get_fdata().astype(np.float32)
    dimX, dimY, dimZ = data.shape

    # Índice por defecto: mitad del eje
    # BrainWeb MNC: dim0=sagital, dim1=coronal, dim2=axial
    default_idx = {"axial": dimX // 2, "sagital": dimZ // 2, "coronal": dimY // 2}
    index = int(request.args.get("index", default_idx[axis]))

    # Extraer el corte 2D
    if axis == "axial":
        slc = data[min(index, dimX - 1), :, :]
    elif axis == "sagital":
        slc = data[:, :, min(index, dimZ - 1)]
    else:
        slc = data[:, min(index, dimY - 1), :]

    # Normalizar a 0-255 (percentil 2-98), en float para poder aplicar el filtro
    p2, p98 = np.percentile(slc, [2, 98])
    rng = p98 - p2 if p98 != p2 else 1
    normalized = np.clip((slc - p2) / rng * 255, 0, 255)

    # Filtro de difusión opcional (sobre la imagen ya normalizada)
    if filter_id != "none":
        normalized = apply_filter(normalized, filter_id, C)

    normalized = normalized.astype(np.uint8)
    # Axial: 1 rotación (90° antihorario), sagital/coronal: 2 rotaciones (180°)
    rotations = 2 if axis in ("sagital", "coronal") else 1
    normalized = np.rot90(normalized, k=rotations)

    # Convertir a PNG
    pil_img = Image.fromarray(normalized, mode="L")
    buf = io.BytesIO()
    pil_img.save(buf, format="PNG")
    buf.seek(0)

    response = send_file(buf, mimetype="image/png")
    response.headers["Cache-Control"] = "public, max-age=86400"
    return response
