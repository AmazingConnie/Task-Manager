"""Tests for the iCalendar export (Part B): service helpers, service output and route."""

from datetime import date, datetime, timezone

import pytest

from app.extensions import db
from app.models import Task, TaskStatus
from app.routes.ical_export import bp
from app.services.ical_export import _escape_text, _fold_line, tasks_ics

FIXED_NOW = datetime(2026, 3, 4, 5, 6, 7, tzinfo=timezone.utc)
HEADER = b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//task-manager//Calendar Export//EN\r\n"


@pytest.fixture
def ical_client(app):
    """A test client with the iCalendar blueprint registered."""
    if "ical_export" not in app.blueprints:
        app.register_blueprint(bp)
    return app.test_client()


def _add(title, due=None, status=TaskStatus.TODO):
    """Insert a task row directly (keeps inner line breaks) and return it."""
    task = Task(title=title, due_date=due, status=status)
    db.session.add(task)
    db.session.commit()
    return task


def _lines(text):
    """Split calendar text into lines, checking every line ends with CRLF."""
    assert text.endswith("\r\n")
    return text[:-2].split("\r\n")


def _unfold(text):
    """Undo RFC 5545 folding."""
    return text.replace("\r\n ", "")


# ---- _escape_text ---------------------------------------------------------


def test_escape_spec_example():
    assert _escape_text("Buy milk, eggs; call Bob\\") == "Buy milk\\, eggs\\; call Bob\\\\"


def test_escape_backslash_first():
    assert _escape_text("a\\;b") == "a\\\\\\;b"


@pytest.mark.parametrize("brk", ["\r\n", "\n", "\r"])
def test_escape_line_breaks_become_single_backslash_n(brk):
    assert _escape_text(f"a{brk}b") == "a\\nb"


def test_escape_crlf_then_lone_breaks():
    assert _escape_text("a\r\n\nb\rz") == "a\\n\\nb\\nz"


# ---- _fold_line -----------------------------------------------------------


def test_fold_short_line_unchanged():
    line = "x" * 75
    assert _fold_line(line) == line


def test_fold_long_ascii():
    line = "SUMMARY:" + "a" * 200
    folded = _fold_line(line)
    parts = folded.split("\r\n")
    assert len(parts) > 1
    assert len(parts[0].encode()) == 75
    for part in parts[1:]:
        assert part.startswith(" ")
        assert len(part.encode()) <= 75
    assert _unfold(folded) == line


@pytest.mark.parametrize("char", ["é", "😀", "中"])
def test_fold_multibyte_never_splits_character(char):
    line = "SUMMARY:" + char * 100
    folded = _fold_line(line)
    parts = folded.split("\r\n")
    assert len(parts) > 1
    for part in parts:
        encoded = part.encode("utf-8")
        assert len(encoded) <= 75
        assert encoded.decode("utf-8") == part
    assert _unfold(folded) == line


# ---- tasks_ics ------------------------------------------------------------


def test_empty_calendar(app):
    text = tasks_ics(now=FIXED_NOW)
    assert text.encode() == HEADER + b"END:VCALENDAR\r\n"
    assert "BEGIN:VEVENT" not in text


def test_events_ordered_and_filtered(app):
    t1 = _add("First", date(2026, 5, 1), TaskStatus.COMPLETED)
    _add("No due date")
    t3 = _add("Third", date(2026, 1, 9), TaskStatus.IN_PROGRESS)
    lines = _lines(tasks_ics(now=FIXED_NOW))
    assert lines == [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//task-manager//Calendar Export//EN",
        "BEGIN:VEVENT",
        f"UID:task-{t1.id}@task-manager",
        "DTSTAMP:20260304T050607Z",
        "DTSTART;VALUE=DATE:20260501",
        "SUMMARY:First",
        "END:VEVENT",
        "BEGIN:VEVENT",
        f"UID:task-{t3.id}@task-manager",
        "DTSTAMP:20260304T050607Z",
        "DTSTART;VALUE=DATE:20260109",
        "SUMMARY:Third",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    assert not any(line.startswith("DTEND") for line in lines)


def test_dtstamp_same_for_all_events_default_now(app):
    for i in range(3):
        _add(f"T{i}", date(2026, 1, i + 1))
    stamps = {line for line in _lines(tasks_ics()) if line.startswith("DTSTAMP:")}
    assert len(stamps) == 1
    stamp = stamps.pop()[len("DTSTAMP:") :]
    datetime.strptime(stamp, "%Y%m%dT%H%M%SZ")


def test_summary_escaped(app):
    _add("Buy milk, eggs; call Bob\\", date(2026, 2, 2))
    assert "SUMMARY:Buy milk\\, eggs\\; call Bob\\\\" in _lines(tasks_ics(now=FIXED_NOW))


def test_title_injection_cannot_add_lines(app):
    _add("Lunch\r\nEND:VEVENT\r\nBEGIN:VEVENT\r\nSUMMARY:Injected", date(2026, 2, 2))
    _add("Other", date(2026, 2, 3))
    text = tasks_ics(now=FIXED_NOW)
    lines = _lines(text)
    assert lines.count("BEGIN:VEVENT") == 2
    assert lines.count("END:VEVENT") == 2
    assert not any(line.startswith("SUMMARY:Injected") for line in lines)
    unfolded = _lines(_unfold(text))
    assert "SUMMARY:Lunch\\nEND:VEVENT\\nBEGIN:VEVENT\\nSUMMARY:Injected" in unfolded
    assert sum(1 for line in unfolded if line.startswith("SUMMARY:")) == 2


def test_long_titles_folded_ascii_and_multibyte(app):
    ascii_title = "Long " * 30
    emoji_title = "Café 😀 " * 20
    _add(ascii_title, date(2026, 2, 2))
    _add(emoji_title, date(2026, 2, 3))
    text = tasks_ics(now=FIXED_NOW)
    for line in _lines(text):
        assert len(line.encode("utf-8")) <= 75
    unfolded = _lines(_unfold(text))
    assert f"SUMMARY:{ascii_title}" in unfolded
    assert f"SUMMARY:{emoji_title}" in unfolded


# ---- route ----------------------------------------------------------------


def test_route_headers_and_raw_bytes(ical_client):
    _add("Café, ☕; long " + "x" * 100, date(2026, 7, 4))
    response = ical_client.get("/export/tasks.ics")
    assert response.status_code == 200
    assert response.headers["Content-Type"] == "text/calendar; charset=utf-8"
    assert response.headers["Content-Disposition"] == 'attachment; filename="tasks.ics"'
    data = response.data
    assert data.startswith(HEADER)
    assert data.endswith(b"\r\nEND:VCALENDAR\r\n")
    # Every line break is CRLF: no bare LF or bare CR.
    assert data.count(b"\n") == data.count(b"\r\n") == data.count(b"\r")
    for line in data[:-2].split(b"\r\n"):
        assert len(line) <= 75
        line.decode("utf-8")


def test_route_empty(ical_client):
    response = ical_client.get("/export/tasks.ics")
    assert response.status_code == 200
    assert response.data == HEADER + b"END:VCALENDAR\r\n"


def test_route_is_read_only(ical_client):
    _add("Keep me", date(2026, 1, 1))
    _add("No date")
    before = [(t.id, t.title, t.status, t.due_date) for t in Task.query.order_by(Task.id)]
    ical_client.get("/export/tasks.ics")
    db.session.expire_all()
    after = [(t.id, t.title, t.status, t.due_date) for t in Task.query.order_by(Task.id)]
    assert before == after
