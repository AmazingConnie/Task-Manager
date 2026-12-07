"""Integration tests for the Calendar feature (docs/SPEC.md, docs/PLAN.md).

The app comes from the shared conftest fixtures, which build it with ``create_app()``.
This file registers no blueprint itself, so every test fails until the orchestrator
registers ``calendar_report`` and ``ical_export`` in ``app/__init__.py``.

The module is marked ``xfail(strict=True)`` until then. Remove the mark at merge time
(docs/PLAN.md step 6); with ``strict=True`` an unexpected pass is reported as a failure.
"""

import re
from datetime import date

import pytest

from app.extensions import db
from app.models import Task, TaskStatus

pytestmark = pytest.mark.xfail(
    strict=True, reason="calendar_report and ical_export are registered at merge time"
)


def _create(client, title, due_date=None):
    """Create a task through the API and return its JSON."""
    body = {"title": title}
    if due_date:
        body["due_date"] = due_date
    resp = client.post("/tasks", json=body)
    assert resp.status_code == 201
    return resp.get_json()


def test_create_app_registers_both_new_blueprints(app):
    assert "calendar_report" in app.blueprints
    assert "ical_export" in app.blueprints


def test_calendar_report_end_to_end(client):
    first = _create(client, "Report draft", "2026-11-03")
    second = _create(client, "Review", "2026-11-03")
    last_day = _create(client, "Month end", "2026-11-30")
    _create(client, "Next month", "2026-12-01")
    _create(client, "No due date")
    done = _create(client, "Already done", "2026-11-18")
    assert client.post(f"/tasks/{done['id']}/complete").status_code == 200

    resp = client.get("/reports/calendar?month=2026-11")

    assert resp.status_code == 200
    body = resp.get_json()
    assert body["month"] == "2026-11"
    assert body["count"] == 4
    assert [d["date"] for d in body["days"]] == ["2026-11-03", "2026-11-18", "2026-11-30"]
    assert [t["id"] for t in body["days"][0]["tasks"]] == [first["id"], second["id"]]
    assert body["days"][1]["tasks"][0]["status"] == TaskStatus.COMPLETED
    assert body["days"][2]["tasks"][0]["id"] == last_day["id"]


def test_calendar_report_bad_month_returns_json_400(client):
    for query in ("", "?month=", "?month=2026-13", "?month=2026-11'%20OR%20'1'='1"):
        resp = client.get(f"/reports/calendar{query}")
        assert resp.status_code == 400, query
        assert "error" in resp.get_json(), query


def test_calendar_report_empty_month(client):
    resp = client.get("/reports/calendar?month=2028-02")
    assert resp.status_code == 200
    assert resp.get_json() == {"month": "2028-02", "count": 0, "days": []}


def test_ical_export_end_to_end(client):
    first = _create(client, "Buy milk, eggs; call Bob", "2026-11-03")
    _create(client, "No due date")
    second = _create(client, "Pay rent", "2026-12-01")

    resp = client.get("/export/tasks.ics")

    assert resp.status_code == 200
    assert resp.headers["Content-Type"] == "text/calendar; charset=utf-8"
    assert resp.headers["Content-Disposition"] == 'attachment; filename="tasks.ics"'
    raw = resp.data
    assert raw.startswith(
        b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//task-manager//Calendar Export//EN\r\n"
    )
    assert raw.endswith(b"END:VCALENDAR\r\n")

    lines = raw.decode("utf-8").split("\r\n")[:-1]
    assert lines.count("BEGIN:VEVENT") == 2
    uids = [line for line in lines if line.startswith("UID:")]
    assert uids == [f"UID:task-{first['id']}@task-manager", f"UID:task-{second['id']}@task-manager"]
    assert "DTSTART;VALUE=DATE:20261103" in lines
    assert "SUMMARY:Buy milk\\, eggs\\; call Bob" in lines
    stamps = {line for line in lines if line.startswith("DTSTAMP:")}
    assert len(stamps) == 1
    assert re.fullmatch(r"DTSTAMP:\d{8}T\d{6}Z", stamps.pop())


def test_ical_export_title_cannot_inject_lines(client):
    # Set the title on the row directly: the API strips titles, which would drop the line breaks.
    db.session.add(
        Task(
            title="Lunch\r\nEND:VEVENT\r\nBEGIN:VEVENT\r\nSUMMARY:Injected",
            due_date=date(2026, 11, 5),
        )
    )
    db.session.commit()

    resp = client.get("/export/tasks.ics")

    assert resp.status_code == 200
    lines = resp.data.decode("utf-8").split("\r\n")
    assert lines.count("BEGIN:VEVENT") == 1
    assert not any(line.startswith("SUMMARY:Injected") for line in lines)


def test_new_endpoints_only_read(client):
    _create(client, "Keep me", "2026-11-10")
    before = client.get("/tasks").get_json()

    assert client.get("/reports/calendar?month=2026-11").status_code == 200
    assert client.get("/export/tasks.ics").status_code == 200

    assert client.get("/tasks").get_json() == before
