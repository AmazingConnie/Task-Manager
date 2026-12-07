"""HTTP route for the calendar report. Thin: parse the request, call a service, return JSON."""

from flask import Blueprint, jsonify, request

from app.services.calendar_report import calendar_report

bp = Blueprint("calendar_report", __name__, url_prefix="/reports")


@bp.get("/calendar")
def calendar():
    """Return tasks due in the required `month` query parameter (YYYY-MM), grouped by day."""
    return jsonify(calendar_report(request.args.get("month")))
