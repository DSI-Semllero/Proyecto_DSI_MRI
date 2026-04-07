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
<<<<<<< HEAD
@volumes_bp.route("/volumes/<volume_id>/download/nifti", methods=["GET"])
def download_volume_nifti(volume_id: str):
    """Descarga el archivo convertido a .nii.gz."""
    from services.file_service import convert_to_nifti
=======


@volumes_bp.route("/volumes/<volume_id>/nifti", methods=["GET"])
def download_volume_as_nifti(volume_id: str):
    """Convierte el .mnc.gz a .nii.gz al vuelo y lo envía al cliente."""
>>>>>>> 7629fa21ab85f8099724cf0d74ad5ea12e1f3c64
    path, error = resolve_volume_path(volume_id)
    if error:
        return jsonify({"error": error}), 404

<<<<<<< HEAD
    nii_path, error = convert_to_nifti(path)
    if error:
        return jsonify({"error": error}), 500

    return send_file(
        nii_path,
        mimetype="application/gzip",
        as_attachment=True,
        download_name=nii_path.name,
    )
=======
    img = nib.load(str(path))
    data = img.get_fdata().astype(np.float32)
    nifti_img = nib.Nifti1Image(data, img.affine)

    buf = io.BytesIO()
    file_map = nifti_img.make_file_map({"image": buf, "header": buf})
    nifti_img.to_file_map(file_map)

    # Comprimir a .nii.gz
    compressed = io.BytesIO()
    compressed.write(gzip.compress(buf.getvalue()))
    compressed.seek(0)

    return send_file(
        compressed,
        mimetype="application/gzip",
        as_attachment=True,
        download_name=f"{volume_id}.nii.gz",
    )


@volumes_bp.route("/volumes/<volume_id>/slice", methods=["GET"])
def get_volume_slice(volume_id: str):
    """
    Devuelve un corte 2D del volumen como imagen PNG.

    Query params:
      axis  = axial | sagital | coronal  (default: axial)
      index = número de corte (default: mitad del eje)

    Ejemplo: GET /api/volumes/normal_t1_pn0_rf0/slice?axis=axial&index=90
    """
    path, error = resolve_volume_path(volume_id)
    if error:
        return jsonify({"error": error}), 404

    axis = request.args.get("axis", "axial")
    if axis not in ("axial", "sagital", "coronal"):
        return jsonify({"error": "axis debe ser: axial, sagital o coronal"}), 400

    img = nib.load(str(path))
    data = img.get_fdata().astype(np.float32)
    dimX, dimY, dimZ = data.shape

    # Índice por defecto: mitad del eje
    default_idx = {"axial": dimZ // 2, "sagital": dimX // 2, "coronal": dimY // 2}
    index = int(request.args.get("index", default_idx[axis]))

    # Extraer el corte 2D
    if axis == "axial":
        slc = data[:, :, min(index, dimZ - 1)]
    elif axis == "sagital":
        slc = data[min(index, dimX - 1), :, :]
    else:
        slc = data[:, min(index, dimY - 1), :]

    # Normalizar a 0-255 (percentil 2-98)
    p2, p98 = np.percentile(slc, [2, 98])
    rng = p98 - p2 if p98 != p2 else 1
    normalized = np.clip((slc - p2) / rng * 255, 0, 255).astype(np.uint8)
    normalized = np.rot90(normalized)

    # Convertir a PNG
    pil_img = Image.fromarray(normalized, mode="L")
    buf = io.BytesIO()
    pil_img.save(buf, format="PNG")
    buf.seek(0)

    return send_file(buf, mimetype="image/png")
>>>>>>> 7629fa21ab85f8099724cf0d74ad5ea12e1f3c64
