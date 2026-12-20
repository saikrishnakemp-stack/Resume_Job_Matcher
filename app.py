"""AI Resume-Job Description Matcher — Flask Application Factory & Entry Point."""

import os
from datetime import datetime
from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
from flask_wtf.csrf import CSRFProtect, CSRFError
from sqlalchemy.exc import SQLAlchemyError

from config import config_map
from models import db
from routes.auth import auth_bp, load_logged_in_user
from routes.main import main_bp
from routes.analysis import analysis_bp

csrf = CSRFProtect()


def create_app(config_name: str | None = None) -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(__name__)

    env = config_name or os.getenv("FLASK_ENV", "development")
    cfg_class = config_map.get(env, config_map["development"])
    app.config.from_object(cfg_class)

    # Ensure uploads folder exists (never publicly exposed)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Initialize extensions
    db.init_app(app)
    csrf.init_app(app)

    if app.config.get("CORS_ORIGINS"):
        CORS(
            app,
            resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
            supports_credentials=True,
        )

    # Register blueprints
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(analysis_bp)

    # Request lifecycle hooks
    app.before_request(load_logged_in_user)

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    # Template context helpers
    @app.context_processor
    def inject_globals():
        return {
            "current_year": datetime.now().year,
            "max_upload_mb": round(app.config["MAX_CONTENT_LENGTH"] / (1024 * 1024)),
        }

    # Error handlers
    @app.errorhandler(CSRFError)
    def handle_csrf_error(e):
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "message": "CSRF token missing or expired."}), 400
        return render_template(
            "errors/error.html",
            code=400,
            title="Session Security Check Failed",
            message="Your form session expired or could not be verified. Please refresh the page and try again.",
        ), 400

    @app.errorhandler(404)
    def handle_404(e):
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "message": "Resource not found."}), 404
        return render_template(
            "errors/error.html",
            code=404,
            title="Page Not Found",
            message="The page you are looking for does not exist or may have been moved.",
        ), 404

    @app.errorhandler(413)
    def handle_413(e):
        max_mb = round(app.config["MAX_CONTENT_LENGTH"] / (1024 * 1024))
        msg = f"The uploaded file exceeds the maximum allowed size of {max_mb} MB."
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "message": msg}), 413
        return render_template(
            "errors/error.html",
            code=413,
            title="File Too Large",
            message=msg,
        ), 413

    @app.errorhandler(500)
    def handle_500(e):
        db.session.rollback()
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "message": "An unexpected server error occurred."}), 500
        return render_template(
            "errors/error.html",
            code=500,
            title="Internal Server Error",
            message="Something went wrong on our side. Please try again in a moment.",
        ), 500

    # Avoid 404 console noise for direct /favicon.ico requests
    @app.route("/favicon.ico")
    def favicon():
        return ("", 204)

    # Initialize database tables gracefully if DB is reachable
    with app.app_context():
        try:
            db.create_all()
        except SQLAlchemyError as exc:
            app.logger.warning(
                "Database tables could not be initialized on startup. "
                "Verify MySQL is running and credentials in .env are correct. Details: %s",
                exc.__class__.__name__,
            )

    return app


app = create_app()

if __name__ == "__main__":
    host = os.getenv("FLASK_HOST", "127.0.0.1")
    port = int(os.getenv("FLASK_PORT", "5000"))
    debug = app.config.get("DEBUG", False)
    if os.getenv("WERKZEUG_RUN_MAIN") != "true":
        url_suffix = "" if port == 80 else f":{port}"
        print(f"ResuGlyph URL: http://resuglyph.localhost{url_suffix}")
    app.run(host=host, port=port, debug=debug)
