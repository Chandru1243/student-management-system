from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from app.auth import is_safe_redirect_url
from app.repositories import user_repository

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate an administrator or user."""
    if getattr(g, "current_user", None) is not None:
        return redirect(url_for("main.dashboard"))

    next_url = request.args.get("next", "") or request.form.get("next", "")
    identifier = ""

    if request.method == "POST":
        identifier = (request.form.get("identifier") or "").strip()
        password = request.form.get("password") or ""

        if not identifier or not password:
            flash("Please enter both your username/email and password.", "danger")
            return (
                render_template(
                    "auth/login.html",
                    identifier=identifier,
                    next_url=next_url,
                ),
                400,
            )

        user = user_repository.verify_credentials(identifier, password)
        if user is None:
            # Generic error avoids leaking whether the username/email exists
            flash("Invalid username/email or password.", "danger")
            return (
                render_template(
                    "auth/login.html",
                    identifier=identifier,
                    next_url=next_url,
                ),
                401,
            )

        session.clear()
        session["user_id"] = int(user["id"])
        session.permanent = True

        flash(f"Welcome back, {user['username']}.", "success")
        if is_safe_redirect_url(next_url):
            return redirect(next_url)
        return redirect(url_for("main.dashboard"))

    return render_template("auth/login.html", identifier=identifier, next_url=next_url)


@auth_bp.route("/logout", methods=["POST"])
def logout():
    """Clear the authenticated session (POST-only with CSRF protection)."""
    session.clear()
    flash("You have been signed out safely.", "success")
    return redirect(url_for("auth.login"))
