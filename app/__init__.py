"""FixFlow — Flask application factory."""
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

db = SQLAlchemy()
migrate = Migrate()


def create_app(config_name='default'):
    """Create and configure the Flask application."""
    from config import config as config_dict

    app = Flask(__name__)
    app.config.from_object(config_dict[config_name])

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)

    # Register blueprints
    from app.routes.catalog import catalog_bp
    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.repairs import repairs_bp
    from app.routes.technicians import technicians_bp
    from app.routes.inventory import inventory_bp
    from app.routes.api import api_bp
    from app.routes.api_import import api_import_bp

    app.register_blueprint(catalog_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp, url_prefix='/admin')
    app.register_blueprint(repairs_bp, url_prefix='/admin/repairs')
    app.register_blueprint(technicians_bp, url_prefix='/admin/technicians')
    app.register_blueprint(inventory_bp, url_prefix='/admin/inventory')
    app.register_blueprint(api_bp, url_prefix='/api')
    app.register_blueprint(api_import_bp)

    # Create tables on first request
    with app.app_context():
        from app import models  # noqa: F401
        db.create_all()

    return app
