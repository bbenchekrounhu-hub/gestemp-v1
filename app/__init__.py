# =============================================================================
#  GestEmp Pro — app/__init__.py
#  Flask application factory
# =============================================================================

from flask import Flask

from app.config import SECRET_KEY
from app.services.db_service import init_db


def create_app() -> Flask:
    """
    Factory Flask.
    Crée et configure l'application, enregistre tous les blueprints.
    """
    app = Flask(
        __name__,
        template_folder='../templates',
        static_folder='../static',
    )
    app.secret_key = SECRET_KEY

    # FIX CRITIQUE — Limite la taille des uploads à 50 MB (protection contre fichiers géants)
    # Flask retourne automatiquement HTTP 413 (Request Entity Too Large) si dépassé
    app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024

    # ── Initialisation base de données ────────────────────────────────────────
    init_db()

    # ── Enregistrement des blueprints ─────────────────────────────────────────
    from app.routes.main_routes   import main_bp
    from app.routes.edt_routes    import edt_bp
    from app.routes.api_routes    import api_bp
    from app.routes.pdf_routes    import pdf_bp
    from app.routes.crud_routes   import crud_bp
    from app.routes.backup_routes import backup_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(edt_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(pdf_bp)
    app.register_blueprint(crud_bp)
    app.register_blueprint(backup_bp)

    return app
