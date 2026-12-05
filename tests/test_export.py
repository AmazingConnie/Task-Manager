"""Tests for the CSV export service and route."""

import csv
import io
from datetime import date

import pytest

from app.extensions import db
from app.models import Task, TaskStatus
from app.routes.export import bp
from app.services.export import tasks_csv

HEADER = ["id", "title", "status", "priority", "due_date", "tags"]


@pytest.fixture
def eclient(app):
    if "export" not in app.blueprints:
        app.register_blueprint(bp)
    return app.test_client()


def _add(title="Task", status=TaskStatus.TODO, priority="medium", due_date=None, tags=""):
    task = Task(title=title, status=status, priority=priority, due_date=due_date, tags=tags)
    db.session.add(task)
    db.session.commit()
    return task


def _rows(text):
    return list(csv.reader(io.StringIO(text)))


def _get_rows(eclient):
    resp = eclient.get("/export/tasks.csv")
    assert resp.status_code == 200
    return _rows(resp.get_data(as_text=True))


# Service-level


def test_service_returns_header_only_when_empty(app):
    assert _rows(tasks_csv()) == [HEADER]


def test_service_writes_rows(app):
    t = _add("Buy milk", TaskStatus.IN_PROGRESS, "high", date(2026, 11, 18), "home,urgent")
    assert _rows(tasks_csv()) == [
        HEADER,
        [str(t.id), "Buy milk", "in_progress", "high", "2026-11-18", "home;urgent"],
    ]


# Route-level


def test_status_content_type_and_disposition(eclient):
    resp = eclient.get("/export/tasks.csv")
    assert resp.status_code == 200
    assert resp.mimetype == "text/csv"
    assert resp.headers["Content-Disposition"] == 'attachment; filename="tasks.csv"'


def test_header_row(eclient):
    _add()
    assert _get_rows(eclient)[0] == HEADER


def test_rows_ordered_by_id(eclient):
    ids = [_add(f"T{i}").id for i in range(3)]
    db.session.delete(db.session.get(Task, ids[1]))
    db.session.commit()
    ids.append(_add("T3").id)
    rows = _get_rows(eclient)[1:]
    assert [int(r[0]) for r in rows] == sorted([ids[0], ids[2], ids[3]])


def test_due_date_empty_vs_dated(eclient):
    _add("no date")
    _add("dated", due_date=date(2026, 1, 5))
    rows = _get_rows(eclient)[1:]
    assert rows[0][4] == ""
    assert rows[1][4] == "2026-01-05"


def test_tags_joined_with_semicolon(eclient):
    _add("a", tags="home,urgent")
    _add("b", tags="")
    _add("c", tags="solo")
    rows = _get_rows(eclient)[1:]
    assert [r[5] for r in rows] == ["home;urgent", "", "solo"]


@pytest.mark.parametrize(
    "title",
    ["comma, here", 'say "hi"', "line1\nline2", 'all, "of"\r\nthem'],
)
def test_special_characters_in_title_round_trip(eclient, title):
    _add(title)
    rows = _get_rows(eclient)
    assert len(rows) == 2
    assert rows[1][1] == title


@pytest.mark.parametrize("prefix", ["=", "+", "-", "@"])
def test_formula_guard_on_title(eclient, prefix):
    _add(prefix + "SUM(A1)")
    assert _get_rows(eclient)[1][1] == "'" + prefix + "SUM(A1)"


@pytest.mark.parametrize("prefix", ["=", "+", "-", "@"])
def test_formula_guard_on_tags(eclient, prefix):
    _add("t", tags=prefix + "cmd,home")
    assert _get_rows(eclient)[1][5] == "'" + prefix + "cmd;home"


def test_formula_guard_example_from_spec(eclient):
    _add('=HYPERLINK("http://x")')
    assert _get_rows(eclient)[1][1] == '\'=HYPERLINK("http://x")'


def test_normal_values_unchanged(eclient):
    _add("Plain title a=b", tags="home,x-y")
    row = _get_rows(eclient)[1]
    assert row[1] == "Plain title a=b"
    assert row[5] == "home;x-y"
