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
from services.lorentzian_service import apply_lorentzian_filter
from services.leclerc_service import apply_leclerc_filter
from services.filter_service import FILTERS, apply_filter
from services.bravo_service import perona_malik_bravo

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
      filter = none | f1 | f2 | f3 | f4   (default: none)
      C      = umbral del filtro (opcional, > 0)
      iter   = número de iteraciones (opcional, default: 5)
      lam    = factor lambda en (0, 0.25] (opcional, default: 0.25)

    Ejemplo: GET /api/volumes/normal_t1_pn0_rf0/slice?axis=axial&index=90&filter=f3
    """
    path, error = resolve_volume_path(volume_id)
    if error:
        return jsonify({"error": error}), 404

    axis = request.args.get("axis", "axial")
    if axis not in ("axial", "sagital", "coronal"):
        return jsonify({"error": "axis debe ser: axial, sagital o coronal"}), 400

    # Parámetros opcionales de filtrado de difusión
    filter_op = request.args.get("filter", "none").strip().lower()
    valid_filters = ("none", "", "f1", "f2", "f3", "f4", "lorentzian", "leclerc", "vera", "bravo", *FILTERS.keys())
    if filter_op not in valid_filters:
        return jsonify({"error": f"Filtro '{filter_op}' no válido. Opciones: ['none', 'f1', 'f2', 'f3', 'f4']"}), 400

    C_param = request.args.get("C")
    iter_param = request.args.get("iter")
    lam_param = request.args.get("lam")

    try:
        C = float(C_param) if C_param is not None else None
        if C is not None and not (0 < C <= 255):
            return jsonify({"error": "El parámetro C debe ser un número positivo entre 0 y 255"}), 400
    except ValueError:
        return jsonify({"error": "El parámetro C debe ser un número válido"}), 400

    try:
        n_iter = int(iter_param) if iter_param is not None else 5
        if n_iter < 0 or n_iter > 50:
            return jsonify({"error": "El parámetro iter debe estar entre 0 y 50"}), 400
    except ValueError:
        return jsonify({"error": "El parámetro iter debe ser un entero válido"}), 400

    try:
        lam = float(lam_param) if lam_param is not None else 0.25
        if lam <= 0 or lam > 0.25:
            return jsonify({"error": "El parámetro lam debe estar en el rango (0, 0.25]"}), 400
    except ValueError:
        return jsonify({"error": "El parámetro lam debe ser un número válido"}), 400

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

    # Normalizar a 0-255 (percentil 2-98) en float64 para poder aplicar el filtro
    p2, p98 = np.percentile(slc, [2, 98])
    rng = p98 - p2 if p98 != p2 else 1
    normalized = np.clip((slc - p2) / rng * 255.0, 0.0, 255.0)

    # Aplicar filtro de difusión si fue solicitado
    try:
        if filter_op in ("f1", "lorentzian"):
            normalized = apply_lorentzian_filter(normalized, C=C, n_iter=n_iter, lam=lam)
        elif filter_op in ("f2", "leclerc"):
            normalized = apply_leclerc_filter(normalized, C=C, n_iter=n_iter, lam=lam)
        elif filter_op in ("f3", "vera") or filter_op in FILTERS:
            key = "f3" if filter_op == "vera" else filter_op
            normalized = apply_filter(normalized, key, C=C, n_iter=n_iter, lam=lam)
        elif filter_op in ("f4", "bravo"):
            c_bravo = C if C is not None else 20.0
            normalized = perona_malik_bravo(normalized, C=c_bravo, n_iter=n_iter, lam=lam)
        normalized = np.clip(normalized, 0.0, 255.0)
    except Exception as e:
        return jsonify({"error": f"Error al aplicar filtro '{filter_op}': {str(e)}"}), 500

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
