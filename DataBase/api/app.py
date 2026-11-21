import os
from pathlib import Path
from flask import Flask, send_from_directory
from routes.volumes import volumes_bp
from routes.chat import chat_bp
from routes.filters import filters_bp

# En produccion (Docker), los archivos estaticos del frontend estan en /app/static
# En desarrollo local, esta ruta no existe y Flask se comporta igual que antes
STATIC_DIR = Path(__file__).resolve().parent.parent.parent / "static"

app = Flask(__name__, static_folder=str(STATIC_DIR) if STATIC_DIR.exists() else None)
app.register_blueprint(volumes_bp, url_prefix="/api")
app.register_blueprint(chat_bp,    url_prefix="/api")
app.register_blueprint(filters_bp, url_prefix="/api")

# Camila va a añadir sus blueprints aquí:
# from routes.health import health_bp
# from routes.config_routes import config_bp
# from routes.runs import runs_bp
# app.register_blueprint(health_bp, url_prefix="/api")
# app.register_blueprint(config_bp, url_prefix="/api")
# app.register_blueprint(runs_bp, url_prefix="/api")


# --- Servir frontend (solo en produccion cuando existe /app/static) ---
if STATIC_DIR.exists():
    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def serve_frontend(path):
        """Sirve el build de Vite. Fallback a index.html para rutas SPA."""
        file_path = STATIC_DIR / path
        if path and file_path.exists() and file_path.is_file():
            return send_from_directory(STATIC_DIR, path)
        return send_from_directory(STATIC_DIR, "index.html")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=True, port=port)