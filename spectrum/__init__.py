import os

from dotenv import load_dotenv
from flask import Flask

from .extensions import db, login_manager, migrate

load_dotenv()


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev"),
        IP_HASH_SALT=os.environ.get("IP_HASH_SALT", "dev-salt"),
        SQLALCHEMY_DATABASE_URI=os.environ.get("DATABASE_URL") or "sqlite:///" + os.path.join(app.instance_path, "spectrum.db"),
        MAX_CONTENT_LENGTH=8 * 1024 * 1024,
        PAGE_SIZE=24,
        UPLOAD_DIR=os.path.join(os.path.dirname(app.root_path), "uploads"),
    )
    if test_config:
        app.config.update(test_config)
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    login_manager.login_view = "main.home"

    from . import models  # noqa: F401  (register tables)
    from .blueprints.main import bp as main_bp

    app.register_blueprint(main_bp)

    from . import security

    security.init_app(app)

    @app.cli.command("update-data")
    def update_data():
        """Run the data update now (DXOMARK, Wikidata, iFixit)."""
        from .updater import run_update

        print(run_update())

    if os.environ.get("SCHEDULER") == "1" and not app.config.get("TESTING"):
        from . import scheduler

        scheduler.start(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(models.User, int(user_id))

    return app
