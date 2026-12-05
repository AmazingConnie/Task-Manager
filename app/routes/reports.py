"""HTTP routes for reports. Thin: parse the request, call a service, return JSON."""

from flask import Blueprint, jsonify, request

from app.services.reports import overdue_report

bp = Blueprint("reports", __name__, url_prefix="/reports")


@bp.get("/overdue")
def overdue():
    """Return overdue tasks as of the optional `today` query parameter (YYYY-MM-DD)."""
    return jsonify(overdue_report(today=request.args.get("today")))
