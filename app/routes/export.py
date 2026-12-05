"""HTTP route for exporting tasks as CSV."""

from flask import Blueprint, Response

from app.services.export import tasks_csv

bp = Blueprint("export", __name__, url_prefix="/export")


@bp.get("/tasks.csv")
def export_tasks_csv():
    """Return all tasks as a downloadable CSV file."""
    return Response(
        tasks_csv(),
        mimetype="text/csv",
        headers={"Content-Disposition": 'attachment; filename="tasks.csv"'},
    )
