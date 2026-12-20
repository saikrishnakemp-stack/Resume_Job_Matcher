"""Authentication routes: registration, login, logout, and route guards."""

import re
from functools import wraps
from urllib.parse import urlparse
from flask import (
    Blueprint,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError

from models import db, User

auth_bp = Blueprint("auth", __name__)

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")


def _is_safe_next_url(target: str | None) -> bool:
    if not target:
        return False
    parsed = urlparse(target)
    return not parsed.scheme and not parsed.netloc and target.startswith("/")


def load_logged_in_user() -> None:
    """Attach the authenticated user to Flask's `g.user` before each request."""
    user_id = session.get("user_id")
    if user_id is None:
        g.user = None
        return
    try:
        g.user = db.session.get(User, user_id)
        if g.user is None:
            session.clear()
    except SQLAlchemyError:
        g.user = None
        g.db_error = True


def login_required(view):
    """Redirect unauthenticated users to the login page."""

    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.get("user") is None:
            flash("Please log in to access this page.", "info")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped_view


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if g.get("user") is not None:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        confirm_password = request.form.get("confirm_password") or ""

        errors = []
        if len(name) < 2 or len(name) > 120:
            errors.append("Full name must be between 2 and 120 characters.")
        if not EMAIL_REGEX.match(email) or len(email) > 180:
            errors.append("Please enter a valid email address.")
        if len(password) < 8:
            errors.append("Password must be at least 8 characters long.")
        if password != confirm_password:
            errors.append("Passwords do not match.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template(
                "auth/register.html",
                form_data={"name": name, "email": email},
            ), 400

        try:
            existing = User.query.filter_by(email=email).first()
            if existing:
                flash("An account with this email already exists. Please log in.", "warning")
                return render_template(
                    "auth/register.html",
                    form_data={"name": name, "email": email},
                ), 409

            user = User(name=name, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()

            session.clear()
            session.permanent = True
            session["user_id"] = user.id
            flash(f"Welcome to ResuGlyph, {user.name}! Your account has been created.", "success")
            return redirect(url_for("main.dashboard"))

        except IntegrityError:
            db.session.rollback()
            flash("An account with this email already exists.", "warning")
            return render_template(
                "auth/register.html",
                form_data={"name": name, "email": email},
            ), 409
        except (OperationalError, SQLAlchemyError):
            db.session.rollback()
            flash(
                "Database connection error. Please ensure MySQL is running and configured properly.",
                "danger",
            )
            return render_template(
                "auth/register.html",
                form_data={"name": name, "email": email},
            ), 503

    return render_template("auth/register.html", form_data={})


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if g.get("user") is not None:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        next_url = request.form.get("next") or request.args.get("next")

        if not email or not password:
            flash("Please enter both your email address and password.", "danger")
            return render_template("auth/login.html", email=email), 400

        try:
            user = User.query.filter_by(email=email).first()
            if user is None or not user.check_password(password):
                flash("Invalid email address or password.", "danger")
                return render_template("auth/login.html", email=email), 401

            session.clear()
            session.permanent = True
            session["user_id"] = user.id
            flash(f"Welcome back, {user.name}!", "success")

            if _is_safe_next_url(next_url):
                return redirect(next_url)
            return redirect(url_for("main.dashboard"))

        except (OperationalError, SQLAlchemyError):
            db.session.rollback()
            flash(
                "Unable to connect to the database. Please verify your MySQL service and .env settings.",
                "danger",
            )
            return render_template("auth/login.html", email=email), 503

    return render_template("auth/login.html", email="")


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out securely.", "success")
    return redirect(url_for("main.index"))
