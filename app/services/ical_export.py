"""iCalendar (RFC 5545) export of tasks with a due date, written by hand."""

from datetime import datetime, timezone

from app.models import Task

CRLF = "\r\n"
MAX_LINE_OCTETS = 75


def _escape_text(value):
    """Escape a TEXT value per RFC 5545 3.3.11 (backslash first, then ; , and line breaks)."""
    value = value or ""
    value = value.replace("\\", "\\\\")
    value = value.replace(";", "\\;")
    value = value.replace(",", "\\,")
    value = value.replace("\r\n", "\\n").replace("\n", "\\n").replace("\r", "\\n")
    return value


def _fold_line(line):
    """Fold a content line into pieces of at most 75 UTF-8 octets joined by CRLF + space.

    Continuation pieces start with one space, which counts toward their 75 octets. A split
    never falls inside a multi-byte character, because the line is cut between characters.
    """
    pieces = []
    current = ""
    current_len = 0
    limit = MAX_LINE_OCTETS
    for char in line:
        size = len(char.encode("utf-8"))
        if current_len + size > limit:
            pieces.append(current)
            current = ""
            current_len = 0
            limit = MAX_LINE_OCTETS - 1
        current += char
        current_len += size
    pieces.append(current)
    return (CRLF + " ").join(pieces)


def _format_dtstamp(now):
    """Return `now` as a UTC iCalendar date-time (YYYYMMDDTHHMMSSZ)."""
    if now is None:
        now = datetime.now(timezone.utc)
    elif now.tzinfo is not None:
        now = now.astimezone(timezone.utc)
    return now.strftime("%Y%m%dT%H%M%SZ")


def tasks_ics(now=None):
    """Return an iCalendar document with one all-day VEVENT per task that has a due date.

    Events are ordered by task id. `now` is an optional UTC datetime used for DTSTAMP; it
    defaults to the current time. Every line, including the last, ends with CRLF.
    """
    dtstamp = _format_dtstamp(now)
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//task-manager//Calendar Export//EN",
    ]
    tasks = Task.query.filter(Task.due_date.isnot(None)).order_by(Task.id).all()
    for task in tasks:
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:task-{task.id}@task-manager",
                f"DTSTAMP:{dtstamp}",
                f"DTSTART;VALUE=DATE:{task.due_date.strftime('%Y%m%d')}",
                f"SUMMARY:{_escape_text(task.title)}",
                "END:VEVENT",
            ]
        )
    lines.append("END:VCALENDAR")
    return "".join(_fold_line(line) + CRLF for line in lines)
