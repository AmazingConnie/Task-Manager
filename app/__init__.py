"""Application factory for the task manager."""

import os

from flask import Flask

from app import config as settings
from app.errors import register_error_handlers
from app.extensions import db


def create_app(config=None):
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///tasks.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY")
    app.config["ADMIN_TOKEN"] = os.environ.get("ADMIN_TOKEN")
    app.config["ATTACHMENTS_DIR"] = settings.ATTACHMENTS_DIR
    if config:
        app.config.update(config)

    db.init_app(app)

    from app.routes.admin import bp as admin_bp
    from app.routes.attachments import bp as attachments_bp
    from app.routes.calendar_report import bp as calendar_report_bp
    from app.routes.export import bp as export_bp
    from app.routes.ical_export import bp as ical_export_bp
    from app.routes.reports import bp as reports_bp
    from app.routes.stats import bp as stats_bp
    from app.routes.tasks import bp as tasks_bp

    app.register_blueprint(tasks_bp)
    app.register_blueprint(stats_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(attachments_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(export_bp)
    app.register_blueprint(calendar_report_bp)
    app.register_blueprint(ical_export_bp)
    register_error_handlers(app)

    with app.app_context():
        db.create_all()

    return app
