from flask import Flask
from .routes.health import health_bp
from .routes.config_routes import config_bp
from .routes.runs import runs_bp
from .routes.stats import stats_bp

app = Flask(__name__)

app.register_blueprint(health_bp, url_prefix="/api")
app.register_blueprint(config_bp, url_prefix="/api")
app.register_blueprint(runs_bp, url_prefix="/api")
app.register_blueprint(stats_bp, url_prefix="/api")

if __name__ == "__main__":
    app.run(debug=True, port=5000)