"""
Tests para la configuración de deploy en Railway.

Cubre:
  - DATA_DIR configurable via variable de entorno
  - Servir frontend estático (SPA fallback)
  - API sigue funcionando con frontend activo
  - gunicorn.conf.py lee PORT del entorno
  - entrypoint.sh es válido y ejecutable

Ejecutar:
    cd DataBase/api && python -m pytest tests/test_deploy.py -v
"""
import importlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest


# ── DATA_DIR configurable ───────────────────────────────────────────────────

def test_config_data_dir_default():
    """Sin variable DATA_DIR, usa el path por defecto (DataBase/data/raw)."""
    env = os.environ.copy()
    env.pop("DATA_DIR", None)
    with patch.dict(os.environ, env, clear=True):
        import config
        importlib.reload(config)
        assert config.DATA_DIR.name == "raw"
        assert "data" in str(config.DATA_DIR)


def test_config_data_dir_from_env():
    """Con DATA_DIR en el entorno, config.DATA_DIR apunta ahí."""
    with patch.dict(os.environ, {"DATA_DIR": "/data/raw"}):
        import config
        importlib.reload(config)
        assert str(config.DATA_DIR) == "/data/raw"


def test_config_data_dir_env_does_not_affect_other_paths():
    """Cambiar DATA_DIR no afecta BASE_DIR, INDEX_FILE, etc."""
    with patch.dict(os.environ, {"DATA_DIR": "/custom/path"}):
        import config
        importlib.reload(config)
        assert str(config.DATA_DIR) == "/custom/path"
        # Las demas rutas siguen relativas a BASE_DIR
        assert "metadata" in str(config.INDEX_FILE)
        assert "config" in str(config.CONFIG_FILE)


# ── Frontend estático (SPA) ─────────────────────────────────────────────────

@pytest.fixture
def app_with_static(tmp_path):
    """Crea una app Flask con un directorio estático simulado."""
    # Crear archivos estáticos simulados
    index_html = tmp_path / "index.html"
    index_html.write_text("<html><body>BrainWeb MRI</body></html>")

    assets_dir = tmp_path / "assets"
    assets_dir.mkdir()
    js_file = assets_dir / "main.abc123.js"
    js_file.write_text("console.log('app')")

    css_file = assets_dir / "style.def456.css"
    css_file.write_text("body { margin: 0 }")

    # Crear app Flask con static dir (simula producción)
    from flask import Flask, send_from_directory
    from routes.volumes import volumes_bp

    test_app = Flask(__name__, static_folder=str(tmp_path))
    test_app.register_blueprint(volumes_bp, url_prefix="/api")

    @test_app.route("/", defaults={"path": ""})
    @test_app.route("/<path:path>")
    def serve_frontend(path):
        file_path = tmp_path / path
        if path and file_path.exists() and file_path.is_file():
            return send_from_directory(tmp_path, path)
        return send_from_directory(tmp_path, "index.html")

    test_app.config["TESTING"] = True
    with test_app.test_client() as c:
        yield c


def test_frontend_root_serves_index(app_with_static):
    """GET / sirve index.html del frontend."""
    r = app_with_static.get("/")
    assert r.status_code == 200
    assert b"BrainWeb MRI" in r.data


def test_frontend_spa_fallback_demo(app_with_static):
    """GET /demo sirve index.html (SPA fallback)."""
    r = app_with_static.get("/demo")
    assert r.status_code == 200
    assert b"BrainWeb MRI" in r.data


def test_frontend_spa_fallback_unknown_route(app_with_static):
    """Rutas desconocidas sirven index.html (SPA fallback)."""
    r = app_with_static.get("/cualquier/ruta")
    assert r.status_code == 200
    assert b"BrainWeb MRI" in r.data


def test_frontend_serves_static_assets(app_with_static):
    """GET /assets/main.abc123.js sirve el archivo JS real."""
    r = app_with_static.get("/assets/main.abc123.js")
    assert r.status_code == 200
    assert b"console.log" in r.data


def test_frontend_serves_css(app_with_static):
    """GET /assets/style.def456.css sirve el archivo CSS real."""
    r = app_with_static.get("/assets/style.def456.css")
    assert r.status_code == 200
    assert b"margin" in r.data


def test_api_works_alongside_frontend(app_with_static):
    """GET /api/volumes sigue funcionando cuando el frontend está activo."""
    r = app_with_static.get("/api/volumes?page_size=1")
    assert r.status_code == 200
    data = r.get_json()
    assert "items" in data
    assert "pagination" in data


def test_api_detail_works_alongside_frontend(app_with_static):
    """GET /api/volumes/<id> sigue retornando JSON, no index.html."""
    r = app_with_static.get("/api/volumes/normal_t1_pn0_rf0")
    assert r.status_code == 200
    data = r.get_json()
    assert data["volume_id"] == "normal_t1_pn0_rf0"


# ── gunicorn.conf.py ────────────────────────────────────────────────────────

def test_gunicorn_config_default_port():
    """gunicorn.conf.py usa puerto 5000 por defecto."""
    env = os.environ.copy()
    env.pop("PORT", None)
    with patch.dict(os.environ, env, clear=True):
        config_ns = {}
        config_path = Path(__file__).resolve().parent.parent / "gunicorn.conf.py"
        exec(config_path.read_text(), config_ns)
        assert "0.0.0.0:5000" in config_ns["bind"]


def test_gunicorn_config_custom_port():
    """gunicorn.conf.py lee PORT del entorno."""
    with patch.dict(os.environ, {"PORT": "8080"}):
        config_ns = {}
        config_path = Path(__file__).resolve().parent.parent / "gunicorn.conf.py"
        exec(config_path.read_text(), config_ns)
        assert "0.0.0.0:8080" in config_ns["bind"]


def test_gunicorn_config_workers():
    """gunicorn.conf.py usa 2 workers por defecto."""
    env = os.environ.copy()
    env.pop("WEB_CONCURRENCY", None)
    with patch.dict(os.environ, env, clear=True):
        config_ns = {}
        config_path = Path(__file__).resolve().parent.parent / "gunicorn.conf.py"
        exec(config_path.read_text(), config_ns)
        assert config_ns["workers"] == 2


def test_gunicorn_config_timeout():
    """gunicorn.conf.py tiene timeout de 120s (procesamiento MRI)."""
    config_ns = {}
    config_path = Path(__file__).resolve().parent.parent / "gunicorn.conf.py"
    exec(config_path.read_text(), config_ns)
    assert config_ns["timeout"] == 120


# ── entrypoint.sh ───────────────────────────────────────────────────────────

def _is_ntfs(path: Path) -> bool:
    """Devuelve True si el archivo vive en un sistema de archivos NTFS."""
    try:
        result = subprocess.run(
            ["findmnt", "--noheadings", "--output", "FSTYPE", "--target", str(path)],
            capture_output=True, text=True,
        )
        fstype = result.stdout.strip().lower()
        # ntfs3 = driver nativo del kernel; fuseblk = ntfs-3g via FUSE
        return fstype in ("ntfs3", "fuseblk") or "ntfs" in fstype
    except FileNotFoundError:
        return False


def test_entrypoint_exists_and_executable():
    """entrypoint.sh existe y tiene permisos de ejecución.

    - Linux (ext4/btrfs/etc.): verifica el bit de ejecución real con os.access.
    - Linux con NTFS montado (desarrollo en Windows): NTFS no soporta bits Unix,
      así que el test se marca xfail automáticamente — no falla el CI real.
    - Windows nativo: os.access siempre devuelve True para archivos existentes,
      así que la aserción pasa sin necesidad de ajuste.
    """
    entrypoint = Path(__file__).resolve().parent.parent.parent.parent / "entrypoint.sh"
    assert entrypoint.exists(), "entrypoint.sh no encontrado"
    if _is_ntfs(entrypoint):
        pytest.xfail("Sistema de archivos NTFS no soporta bits de ejecución Unix")
    assert os.access(entrypoint, os.X_OK), "entrypoint.sh no tiene permisos de ejecución"


def test_entrypoint_valid_bash_syntax():
    """entrypoint.sh tiene sintaxis bash válida."""
    entrypoint = Path(__file__).resolve().parent.parent.parent.parent / "entrypoint.sh"
    result = subprocess.run(
        ["bash", "-n", str(entrypoint)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"Error de sintaxis en entrypoint.sh: {result.stderr}"


def test_entrypoint_uses_data_dir_env():
    """entrypoint.sh referencia la variable DATA_DIR."""
    entrypoint = Path(__file__).resolve().parent.parent.parent.parent / "entrypoint.sh"
    content = entrypoint.read_text()
    assert "DATA_DIR" in content


def test_entrypoint_checks_file_count():
    """entrypoint.sh verifica si hay 108 archivos antes de descargar."""
    entrypoint = Path(__file__).resolve().parent.parent.parent.parent / "entrypoint.sh"
    content = entrypoint.read_text()
    assert "108" in content


def test_entrypoint_downloads_both_subjects():
    """entrypoint.sh descarga tanto 'normal' como 'ms'."""
    entrypoint = Path(__file__).resolve().parent.parent.parent.parent / "entrypoint.sh"
    content = entrypoint.read_text()
    assert "'normal'" in content
    assert "'ms'" in content


def test_entrypoint_ends_with_gunicorn():
    """entrypoint.sh termina ejecutando gunicorn."""
    entrypoint = Path(__file__).resolve().parent.parent.parent.parent / "entrypoint.sh"
    content = entrypoint.read_text().strip()
    assert "exec gunicorn" in content


def test_entrypoint_downloads_in_background():
    """entrypoint.sh lanza la descarga en background para no bloquear el healthcheck."""
    entrypoint = Path(__file__).resolve().parent.parent.parent.parent / "entrypoint.sh"
    content = entrypoint.read_text()
    assert "download_data &" in content


# ── Archivos de deploy ──────────────────────────────────────────────────────

def test_dockerfile_exists():
    """Dockerfile existe en la raíz del proyecto."""
    dockerfile = Path(__file__).resolve().parent.parent.parent.parent / "Dockerfile"
    assert dockerfile.exists()


def test_dockerfile_multi_stage():
    """Dockerfile usa multi-stage build (Node + Python)."""
    dockerfile = Path(__file__).resolve().parent.parent.parent.parent / "Dockerfile"
    content = dockerfile.read_text()
    assert "FROM node:" in content, "Falta stage de Node"
    assert "FROM python:" in content, "Falta stage de Python"
    assert "frontend-build" in content, "Falta alias frontend-build"


def test_dockerfile_copies_frontend_build():
    """Dockerfile copia el build del frontend a /app/static."""
    dockerfile = Path(__file__).resolve().parent.parent.parent.parent / "Dockerfile"
    content = dockerfile.read_text()
    assert "--from=frontend-build" in content
    assert "/app/static" in content


def test_railway_toml_exists():
    """railway.toml existe con configuración de deploy."""
    toml = Path(__file__).resolve().parent.parent.parent.parent / "railway.toml"
    assert toml.exists()
    content = toml.read_text()
    assert "dockerfile" in content.lower()
    assert "healthcheckPath" in content


def test_dockerignore_excludes_data():
    """dockerignore excluye archivos de datos pesados."""
    dockerignore = Path(__file__).resolve().parent.parent.parent.parent / ".dockerignore"
    assert dockerignore.exists()
    content = dockerignore.read_text()
    assert "DataBase/data/" in content
    assert "*.mnc.gz" in content
    assert ".git" in content
