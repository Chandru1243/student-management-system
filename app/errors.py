from flask import flash, g, redirect, render_template, request, url_for
from flask_wtf.csrf import CSRFError

from app.database import get_db_exceptions


def register_error_handlers(app) -> None:
    """Register friendly HTTP, CSRF, and database error handlers."""

    @app.errorhandler(403)
    def forbidden_error(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found_error(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_server_error(error):
        return render_template("errors/500.html"), 500

    for db_exc_cls in get_db_exceptions():

        @app.errorhandler(db_exc_cls)
        def database_error(error):
            app.logger.exception("Database error: %s", error)
            return render_template("errors/500.html"), 500

    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        flash(
            "Your session expired or the form token was invalid. Please try again.",
            "warning",
        )
        referrer = request.referrer
        if referrer and referrer.startswith(request.host_url):
            return redirect(referrer)
        if getattr(g, "current_user", None) is not None:
            return redirect(url_for("main.dashboard"))
        return redirect(url_for("auth.login"))
