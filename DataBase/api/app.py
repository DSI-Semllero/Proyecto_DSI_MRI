from flask import Flask
from routes.volumes import volumes_bp

app = Flask(__name__)
app.register_blueprint(volumes_bp, url_prefix="/api")

# Camila va a añadir sus blueprints aquí:
# from routes.health import health_bp
# from routes.config_routes import config_bp
# from routes.runs import runs_bp
# app.register_blueprint(health_bp, url_prefix="/api")
# app.register_blueprint(config_bp, url_prefix="/api")
# app.register_blueprint(runs_bp, url_prefix="/api")

if __name__ == "__main__":
    app.run(debug=True, port=5000)