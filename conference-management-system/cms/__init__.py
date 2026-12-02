import os
from dotenv import load_dotenv
from flask import Flask
from flask_wtf.csrf import CSRFProtect
from .models import db, User

csrf = CSRFProtect()


def _database_url(instance_path):
    url = os.getenv("DATABASE_URL", "").strip()
    if url:
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql+psycopg://", 1)
        elif url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+psycopg://", 1)
        return url
    # Local-only fallback. Vercel deployments should always set DATABASE_URL.
    return "sqlite:///" + os.path.join(instance_path, "conference_local.db")


def create_app():
    load_dotenv()
    app = Flask(__name__, instance_relative_config=True)
    os.makedirs(app.instance_path, exist_ok=True)
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY", "local-development-secret-change-me"),
        SQLALCHEMY_DATABASE_URI=_database_url(app.instance_path),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        MAX_CONTENT_LENGTH=8 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("VERCEL", "") == "1",
        WTF_CSRF_TIME_LIMIT=3600,
    )

    db.init_app(app)
    csrf.init_app(app)

    from .auth import auth_bp
    from .routes import main_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)

    @app.errorhandler(403)
    def forbidden(_error):
        from flask import render_template
        return render_template("403.html"), 403

    @app.errorhandler(404)
    def not_found(_error):
        from flask import render_template
        return render_template("404.html"), 404

    @app.context_processor
    def inject_globals():
        from flask import session
        return {"current_user": db.session.get(User, session.get("user_id")) if session.get("user_id") else None}

    with app.app_context():
        try:
            db.create_all()
            _seed_admin(app)
        except Exception:
            # Do not crash the serverless import if the database is temporarily unavailable.
            # Requests that need the database will still report the underlying connection issue.
            app.logger.exception("Database initialisation failed")

    return app


def _seed_admin(app):
    email = os.getenv("ADMIN_EMAIL")
    password = os.getenv("ADMIN_PASSWORD")
    if not email and os.getenv("SEED_DEMO_ADMIN") == "1" and not os.getenv("VERCEL"):
        email, password = "admin@conference.local", "Admin@12345"
    if not email or not password:
        return
    existing = User.query.filter_by(email=email.lower().strip()).first()
    if not existing:
        admin = User(name="Conference Administrator", email=email.lower().strip(), role="admin")
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
