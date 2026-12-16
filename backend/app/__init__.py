from flask import Flask

from .blueprints import analytics, auth, budget, chatbot, expenses, tips
from .cli import register_cli
from .config import load_config
from .errors import register_error_handlers
from .extensions import db, jwt, migrate


def create_app(overrides: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(load_config())
    app.config.update(overrides or {})
    app.json.ensure_ascii = False

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    register_error_handlers(app)
    register_cli(app)

    for module in (auth, budget, expenses, analytics, tips, chatbot):
        app.register_blueprint(module.bp, url_prefix="/api")

    @app.get("/api/health")
    def health():
        db.session.execute(db.text("SELECT 1"))
        return {"status": "ok"}

    return app
