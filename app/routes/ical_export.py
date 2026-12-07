"""HTTP route for exporting tasks as an iCalendar file."""

from flask import Blueprint, Response

from app.services.ical_export import tasks_ics

bp = Blueprint("ical_export", __name__, url_prefix="/export")


@bp.get("/tasks.ics")
def export_tasks_ics():
    """Return tasks with a due date as a downloadable iCalendar file."""
    return Response(
        tasks_ics().encode("utf-8"),
        content_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="tasks.ics"'},
    )
