from flask import Blueprint, jsonify, render_template

from app.auth import admin_required
from app.database import check_db_health
from app.repositories import student_repository

main_bp = Blueprint("main", __name__)


@main_bp.route("/health")
def health_check():
    """Public health-check endpoint for Render/uptime monitors (no PII exposed)."""
    healthy, backend = check_db_health()
    payload = {
        "status": "ok" if healthy else "degraded",
        "database": "connected" if healthy else "unreachable",
        "engine": backend,
    }
    return jsonify(payload), (200 if healthy else 503)


@main_bp.route("/")
@admin_required
def dashboard():
    """Render the main admin dashboard with summary statistics."""
    stats = student_repository.get_dashboard_stats()
    return render_template("dashboard.html", stats=stats)
