"""Read-only calendar report: tasks due in one month, grouped by due date."""

import calendar
import re
from datetime import date

from app.errors import ValidationError
from app.models import Task

_MONTH_PATTERN = re.compile(r"\d{4}-(0[1-9]|1[0-2])")


def _parse_month(month):
    """Return (first_day, last_day) for a YYYY-MM string; raise ValidationError if invalid."""
    if month is None or month == "":
        raise ValidationError("month is required (YYYY-MM)")
    if not isinstance(month, str) or not _MONTH_PATTERN.fullmatch(month):
        raise ValidationError("month must be in YYYY-MM format")
    year, mon = int(month[:4]), int(month[5:])
    if year < 1:
        raise ValidationError("month must be in YYYY-MM format")
    last = calendar.monthrange(year, mon)[1]
    return date(year, mon, 1), date(year, mon, last)


def calendar_report(month):
    """Return the tasks due in `month` (YYYY-MM), grouped by due date.

    The value is validated before any query runs. Tasks of any status are included; tasks
    without a due date never are. `days` holds only dates with at least one task, earliest
    first, and tasks within a day are sorted by id. Each task is `Task.to_dict()`.
    """
    first, last = _parse_month(month)
    tasks = (
        Task.query.filter(Task.due_date.isnot(None), Task.due_date >= first, Task.due_date <= last)
        .order_by(Task.due_date, Task.id)
        .all()
    )
    days = []
    for task in tasks:
        key = task.due_date.isoformat()
        if not days or days[-1]["date"] != key:
            days.append({"date": key, "tasks": []})
        days[-1]["tasks"].append(task.to_dict())
    return {"month": month, "count": len(tasks), "days": days}
