"""Tests for the overdue report (service and route)."""

from datetime import date, timedelta

import pytest

from app.errors import ValidationError
from app.routes.reports import bp
from app.services import tasks as svc
from app.services.reports import overdue_report

TODAY = date(2026, 11, 18)


@pytest.fixture
def rclient(app):
    if "reports" not in app.blueprints:
        app.register_blueprint(bp)
    return app.test_client()


def _seed():
    """Create a mix of overdue and non-overdue tasks; return the overdue ones in expected order."""
    late_b = svc.create_task("late b", due_date="2026-11-10")
    oldest = svc.create_task("oldest", due_date="2026-11-01")
    late_c = svc.create_task("late c", due_date="2026-11-10")
    yesterday = svc.create_task("yesterday", due_date="2026-11-17")
    svc.create_task("due today", due_date="2026-11-18")
    svc.create_task("future", due_date="2026-11-30")
    svc.create_task("no due date")
    done = svc.create_task("done but late", due_date="2026-10-01")
    svc.complete_task(done.id)
    return [oldest, late_b, late_c, yesterday]


# Service-level tests


def test_service_empty_database(app):
    assert overdue_report(today=TODAY) == {"today": "2026-11-18", "count": 0, "tasks": []}


def test_service_returns_overdue_tasks_sorted_with_days(app):
    expected = _seed()
    report = overdue_report(today=TODAY)
    assert report["today"] == "2026-11-18"
    assert report["count"] == 4
    assert [t["id"] for t in report["tasks"]] == [t.id for t in expected]
    assert [t["days_overdue"] for t in report["tasks"]] == [17, 8, 8, 1]


def test_service_items_are_to_dict_plus_days_overdue(app):
    task = svc.create_task("late", due_date="2026-11-15", tags=["home"])
    item = overdue_report(today=TODAY)["tasks"][0]
    assert item == {**task.to_dict(), "days_overdue": 3}


def test_service_tie_on_due_date_broken_by_id(app):
    first = svc.create_task("first", due_date="2026-11-10")
    second = svc.create_task("second", due_date="2026-11-10")
    ids = [t["id"] for t in overdue_report(today=TODAY)["tasks"]]
    assert ids == [first.id, second.id]


def test_service_excludes_due_today_completed_and_no_due_date(app):
    svc.create_task("due today", due_date="2026-11-18")
    svc.create_task("no due date")
    done = svc.create_task("done", due_date="2026-11-01")
    svc.complete_task(done.id)
    assert overdue_report(today=TODAY)["count"] == 0


def test_service_accepts_iso_string(app):
    svc.create_task("late", due_date="2026-11-17")
    report = overdue_report(today="2026-11-18")
    assert report["today"] == "2026-11-18"
    assert report["count"] == 1


def test_service_defaults_to_server_date(app):
    svc.create_task("far past", due_date="2000-01-01")
    report = overdue_report()
    assert report["today"] == date.today().isoformat()
    assert report["count"] == 1
    assert report["tasks"][0]["days_overdue"] == (date.today() - date(2000, 1, 1)).days


@pytest.mark.parametrize(
    "bad", ["", "not-a-date", "2026-13-01", "2026-02-30", "20261118", "2026-1-5"]
)
def test_service_invalid_today_raises_validation_error(app, bad):
    with pytest.raises(ValidationError, match="today"):
        overdue_report(today=bad)


# Route tests


def test_route_returns_report(rclient):
    expected = _seed()
    response = rclient.get("/reports/overdue?today=2026-11-18")
    assert response.status_code == 200
    body = response.get_json()
    assert body["today"] == "2026-11-18"
    assert body["count"] == 4
    assert [t["id"] for t in body["tasks"]] == [t.id for t in expected]
    assert [t["days_overdue"] for t in body["tasks"]] == [17, 8, 8, 1]
    titles = {t["title"] for t in body["tasks"]}
    assert not titles & {"due today", "future", "no due date", "done but late"}


def test_route_due_today_not_overdue(rclient):
    svc.create_task("due today", due_date="2026-11-18")
    body = rclient.get("/reports/overdue?today=2026-11-18").get_json()
    assert body["count"] == 0
    assert body["tasks"] == []


def test_route_without_today_uses_server_date(rclient):
    server_today = date.today()
    svc.create_task("yesterday", due_date=(server_today - timedelta(days=1)).isoformat())
    svc.create_task("today", due_date=server_today.isoformat())
    body = rclient.get("/reports/overdue").get_json()
    assert body["today"] == server_today.isoformat()
    assert body["count"] == 1
    assert body["tasks"][0]["days_overdue"] == 1


@pytest.mark.parametrize("bad", ["garbage", "2026-02-30", ""])
def test_route_invalid_today_returns_400(rclient, bad):
    response = rclient.get(f"/reports/overdue?today={bad}")
    assert response.status_code == 400
    body = response.get_json()
    assert "error" in body
    assert "today" in body["error"]
