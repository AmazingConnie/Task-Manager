"""Tests for the calendar report (service and route)."""

import pytest

from app.errors import ValidationError
from app.extensions import db
from app.models import Task, TaskStatus
from app.routes.calendar_report import bp
from app.services import tasks as svc
from app.services.calendar_report import calendar_report

BAD_MONTHS = [
    "2026-1",
    "2026-13",
    "2026-00",
    "26-11",
    "2026-11-05",
    "2026/11",
    " 2026-11",
    "2026-11 ",
    "2026-11\n",
    "0000-01",
    "2026-11' OR '1'='1",
    "abcd-ef",
]


@pytest.fixture
def cclient(app):
    if "calendar_report" not in app.blueprints:
        app.register_blueprint(bp)
    return app.test_client()


def _snapshot():
    return sorted((t.id, tuple(sorted(t.to_dict().items(), key=str))) for t in Task.query.all())


def _ids(day):
    return [t["id"] for t in day["tasks"]]


# Service-level tests


def test_service_empty_month(app):
    assert calendar_report("2026-11") == {"month": "2026-11", "count": 0, "days": []}


@pytest.mark.parametrize("month", [None, ""])
def test_service_missing_month(app, month):
    with pytest.raises(ValidationError):
        calendar_report(month)


@pytest.mark.parametrize("month", BAD_MONTHS)
def test_service_bad_month(app, month):
    with pytest.raises(ValidationError):
        calendar_report(month)


def test_service_groups_and_sorts(app):
    b = svc.create_task("b", due_date="2026-11-18")
    a = svc.create_task("a", due_date="2026-11-03")
    c = svc.create_task("c", due_date="2026-11-18")
    svc.create_task("no due date")
    svc.create_task("other month", due_date="2026-10-18")

    result = calendar_report("2026-11")

    assert result["month"] == "2026-11"
    assert result["count"] == 3
    assert [d["date"] for d in result["days"]] == ["2026-11-03", "2026-11-18"]
    assert _ids(result["days"][0]) == [a.id]
    assert _ids(result["days"][1]) == [b.id, c.id]
    assert result["days"][0]["tasks"][0] == db.session.get(Task, a.id).to_dict()


def test_service_includes_completed(app):
    done = svc.create_task("done", due_date="2026-11-05")
    svc.complete_task(done.id)
    result = calendar_report("2026-11")
    assert result["count"] == 1
    assert result["days"][0]["tasks"][0]["status"] == TaskStatus.COMPLETED


def test_service_boundaries(app):
    before = svc.create_task("before", due_date="2026-10-31")
    first = svc.create_task("first", due_date="2026-11-01")
    last = svc.create_task("last", due_date="2026-11-30")
    after = svc.create_task("after", due_date="2026-12-01")

    result = calendar_report("2026-11")
    ids = [i for d in result["days"] for i in _ids(d)]
    assert ids == [first.id, last.id]
    assert before.id not in ids and after.id not in ids


def test_service_leap_february(app):
    leap = svc.create_task("leap", due_date="2028-02-29")
    svc.create_task("march", due_date="2028-03-01")
    result = calendar_report("2028-02")
    assert result["count"] == 1
    assert result["days"] == [{"date": "2028-02-29", "tasks": [leap.to_dict()]}]


def test_service_non_leap_february(app):
    last = svc.create_task("last", due_date="2027-02-28")
    svc.create_task("march", due_date="2027-03-01")
    result = calendar_report("2027-02")
    assert result["count"] == 1
    assert _ids(result["days"][0]) == [last.id]


def test_service_december_boundary(app):
    dec = svc.create_task("dec", due_date="2026-12-31")
    svc.create_task("jan", due_date="2027-01-01")
    result = calendar_report("2026-12")
    assert [i for d in result["days"] for i in _ids(d)] == [dec.id]


# Route-level tests


def test_route_ok(cclient):
    t = svc.create_task("t", due_date="2026-11-03")
    resp = cclient.get("/reports/calendar?month=2026-11")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body == {
        "month": "2026-11",
        "count": 1,
        "days": [{"date": "2026-11-03", "tasks": [db.session.get(Task, t.id).to_dict()]}],
    }


def test_route_empty_month(cclient):
    resp = cclient.get("/reports/calendar?month=2026-11")
    assert resp.status_code == 200
    assert resp.get_json() == {"month": "2026-11", "count": 0, "days": []}


@pytest.mark.parametrize("query", ["", "?month=", "?other=2026-11"])
def test_route_missing_month(cclient, query):
    resp = cclient.get(f"/reports/calendar{query}")
    assert resp.status_code == 400
    assert "error" in resp.get_json()


@pytest.mark.parametrize("month", BAD_MONTHS)
def test_route_bad_month(cclient, month):
    resp = cclient.get("/reports/calendar", query_string={"month": month})
    assert resp.status_code == 400
    assert "error" in resp.get_json()


def test_route_injection_changes_nothing(cclient):
    svc.create_task("a", due_date="2026-11-03")
    svc.create_task("b")
    before = _snapshot()
    resp = cclient.get("/reports/calendar", query_string={"month": "2026-11' OR '1'='1"})
    assert resp.status_code == 400
    db.session.expire_all()
    assert _snapshot() == before


def test_route_is_read_only(cclient):
    svc.create_task("a", due_date="2026-11-03")
    done = svc.create_task("b", due_date="2026-11-20")
    svc.complete_task(done.id)
    svc.create_task("c")
    before = _snapshot()
    count_before = Task.query.count()

    resp = cclient.get("/reports/calendar?month=2026-11")
    assert resp.status_code == 200

    db.session.expire_all()
    assert Task.query.count() == count_before
    assert _snapshot() == before
