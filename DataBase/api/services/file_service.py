from pathlib import Path
<<<<<<< HEAD
import tempfile
import nibabel as nib
=======
from config import DATA_DIR
>>>>>>> 7629fa21ab85f8099724cf0d74ad5ea12e1f3c64
from services.index_service import get_volume_by_id


def resolve_volume_path(volume_id: str) -> tuple[Path | None, str | None]:
<<<<<<< HEAD
=======
    """
    Busca un volumen por ID y devuelve su ruta absoluta en disco.
    Retorna (path, error_message). Si hay error, path es None.
    """
>>>>>>> 7629fa21ab85f8099724cf0d74ad5ea12e1f3c64
    volume = get_volume_by_id(volume_id)
    if volume is None:
        return None, f"Volumen '{volume_id}' no encontrado en el índice."

<<<<<<< HEAD
    path = Path(volume["full_path"])  # usa full_path en vez de path
=======
    path = DATA_DIR / volume["path"]
>>>>>>> 7629fa21ab85f8099724cf0d74ad5ea12e1f3c64
    if not path.exists():
        return None, f"El archivo existe en el índice pero no está en disco: {path.name}"

    return path, None
<<<<<<< HEAD

def convert_to_nifti(mnc_path: Path) -> tuple[Path | None, str | None]:
    """
    Convierte un archivo .mnc.gz a .nii.gz usando nibabel.
    Retorna (ruta_nifti, error_message).
    """
    try:
        img = nib.load(str(mnc_path))
        tmp_dir = tempfile.mkdtemp()
        nii_filename = mnc_path.stem.replace(".mnc", "") + ".nii.gz"
        nii_path = Path(tmp_dir) / nii_filename
        nib.save(img, str(nii_path))
        return nii_path, None
    except Exception as e:
        return None, f"Error convirtiendo a NIfTI: {str(e)}"
=======
>>>>>>> 7629fa21ab85f8099724cf0d74ad5ea12e1f3c64
