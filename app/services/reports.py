"""Read-only reports for the team dashboard."""

import re
from datetime import date, datetime

from app.errors import ValidationError
from app.models import Task, TaskStatus

_DATE_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}")


def _parse_today(value):
    """Return a date from None, a date, or a YYYY-MM-DD string; raise ValidationError if invalid."""
    if value is None:
        return date.today()
    if isinstance(value, date):
        return value
    if not isinstance(value, str) or not _DATE_PATTERN.fullmatch(value):
        raise ValidationError("today must be a date in YYYY-MM-DD format")
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValidationError("today must be a valid date in YYYY-MM-DD format") from exc


def _is_overdue(task, today):
    return (
        task.due_date is not None and task.due_date < today and task.status != TaskStatus.COMPLETED
    )


def overdue_report(today=None):
    """Return the overdue report: tasks past their due date that are not completed.

    `today` may be None (use the server's current date), a `date`, or a YYYY-MM-DD string.
    Tasks are sorted by due date, oldest first, then by id. Each item is `Task.to_dict()`
    plus `days_overdue`, the whole days between the due date and `today`.
    """
    today = _parse_today(today)
    candidates = (
        Task.query.filter(Task.due_date.isnot(None), Task.due_date < today)
        .order_by(Task.due_date, Task.id)
        .all()
    )
    tasks = []
    for task in candidates:
        if not _is_overdue(task, today):
            continue
        item = task.to_dict()
        item["days_overdue"] = (today - task.due_date).days
        tasks.append(item)
    return {"today": today.isoformat(), "count": len(tasks), "tasks": tasks}
