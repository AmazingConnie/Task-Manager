"""CSV export of tasks."""

import csv
import io

from app.models import Task

HEADER = ("id", "title", "status", "priority", "due_date", "tags")
FORMULA_PREFIXES = ("=", "+", "-", "@")


def _guard_formula(value):
    """Prefix a single quote so spreadsheets do not treat the value as a formula."""
    if value and value.startswith(FORMULA_PREFIXES):
        return "'" + value
    return value


def _join_tags(tags):
    """Turn the comma-joined DB tags string into a `;`-joined string, dropping empty tags."""
    return ";".join(t for t in (tags or "").split(",") if t)


def tasks_csv():
    """Return every task as CSV text, one row per task ordered by id, with a header row."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(HEADER)
    for task in Task.query.order_by(Task.id).all():
        writer.writerow(
            [
                task.id,
                _guard_formula(task.title),
                task.status,
                task.priority,
                task.due_date.isoformat() if task.due_date else "",
                _guard_formula(_join_tags(task.tags)),
            ]
        )
    return buffer.getvalue()
