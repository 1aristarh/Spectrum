import os

from dotenv import load_dotenv
from flask import Flask

from .extensions import csrf, db, limiter, login_manager, migrate

load_dotenv()


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev"),
        IP_HASH_SALT=os.environ.get("IP_HASH_SALT", "dev-salt"),
        SQLALCHEMY_DATABASE_URI=os.environ.get("DATABASE_URL") or "sqlite:///" + os.path.join(app.instance_path, "spectrum.db"),
        MAX_CONTENT_LENGTH=8 * 1024 * 1024,
        PAGE_SIZE=24,
        GOOGLE_CLIENT_ID=os.environ.get("GOOGLE_CLIENT_ID"),
        GOOGLE_CLIENT_SECRET=os.environ.get("GOOGLE_CLIENT_SECRET"),
        TURNSTILE_SITEKEY=os.environ.get("TURNSTILE_SITEKEY"),
        TURNSTILE_SECRET=os.environ.get("TURNSTILE_SECRET"),
        MAIL_SERVER=os.environ.get("MAIL_SERVER"),
        MAIL_PORT=int(os.environ.get("MAIL_PORT", "587")),
        MAIL_USERNAME=os.environ.get("MAIL_USERNAME"),
        MAIL_PASSWORD=os.environ.get("MAIL_PASSWORD"),
        MAIL_FROM=os.environ.get("MAIL_FROM", "Spectrum <no-reply@localhost>"),
        RATELIMIT_STORAGE_URI="memory://",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        UPLOAD_DIR=os.path.join(os.path.dirname(app.root_path), "uploads"),
    )
    if test_config:
        app.config.update(test_config)
    if app.config.get("TESTING"):
        app.config.setdefault("WTF_CSRF_ENABLED", False)
        app.config.setdefault("RATELIMIT_ENABLED", False)
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    limiter.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "accounts.signin"

    from . import models  # noqa: F401  (register tables)
    from .blueprints.main import bp as main_bp

    app.register_blueprint(main_bp)
    from .blueprints.accounts import bp as accounts_bp
    from .blueprints.admin import bp as admin_bp, create_admin
    from .blueprints.community import bp as community_bp

    app.register_blueprint(accounts_bp)
    app.register_blueprint(community_bp)
    app.register_blueprint(admin_bp, url_prefix=os.environ.get("ADMIN_PATH", "/admin"))
    app.cli.add_command(create_admin)

    from . import posts as post_svc
    import re as _re

    app.jinja_env.filters["tidy"] = __import__("spectrum.specfmt", fromlist=["tidy"]).tidy
    app.jinja_env.filters["md"] = lambda s: __import__("markupsafe").Markup(post_svc.render_md(s))
    app.jinja_env.filters["md_plain"] = lambda s: _re.sub(r"\s+", " ", _re.sub(r"<[^>]+>", " ", post_svc.render_md(s))).strip()

    from . import security

    security.init_app(app)

    from . import share

    share.register(app)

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
