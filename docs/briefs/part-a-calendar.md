# Delegation brief: Part A, calendar report

## Task
Build `GET /reports/calendar?month=YYYY-MM`. It returns the tasks due in that month, grouped by
due date. Only Part A of `docs/SPEC.md`. Do not build Part B (`/export/tasks.ics`).

## Files you own
- `app/services/calendar_report.py` (new): public function `calendar_report(month)` that
  validates `month`, queries through the ORM and returns the response dict. Raises
  `ValidationError` from `app/errors.py` for bad input.
- `app/routes/calendar_report.py` (new): `bp = Blueprint("calendar_report", __name__,
  url_prefix="/reports")` with a thin `GET /calendar` handler. It reads `request.args.get("month")`,
  calls the service and returns `jsonify(...)`.
- `tests/test_calendar_report.py` (new): service and route tests. Register the blueprint on the
  conftest `app` fixture with this guard:
  `if "calendar_report" not in app.blueprints: app.register_blueprint(bp)`.
  Define any extra fixtures in this file.

Reuse `Task`, `Task.to_dict()` (`app/models.py`), `ValidationError` (`app/errors.py`) and `db`
(`app/extensions.py`). Do not name a module `calendar.py`. The standard library
`calendar.monthrange` may be used for the last day of the month.

## Do NOT modify
- `app/__init__.py` and `README.md` (the orchestrator registers the blueprint and documents it at merge).
- `tests/conftest.py`, `tests/test_integration.py`, and every other existing test file.
- `app/routes/reports.py`, `app/services/reports.py`, `app/models.py`, `app/errors.py`,
  `app/extensions.py`.
- `requirements.txt`, `pyproject.toml` (no new dependencies).
- Builder B's files: `app/routes/ical_export.py`, `app/services/ical_export.py`,
  `tests/test_ical_export.py`.

## Acceptance criteria
From `docs/SPEC.md` Part A:

1. `month` is required. If it is missing or empty, return 400 with the usual JSON error body
   (`{"error": ...}`).
2. **[Security]** `month` must match `^\d{4}-(0[1-9]|1[0-2])$` exactly (use `re.fullmatch`, not
   `re.match` with `$`, so a trailing newline is rejected). Anything else returns 400. That
   includes `2026-1`, `2026-13`, `2026-00`, `26-11`, `2026-11-05`, `2026/11`, and values with
   leading or trailing spaces. Check the value before any query runs.
3. **[Security]** `month` is never put into a raw SQL string. Turn the range into `date` objects
   and query through the ORM. `?month=2026-11' OR '1'='1` returns 400 and changes nothing.
4. A task is in the month when it has a due date between the first and the last day of the month,
   both included. Status does not matter, so completed tasks are included. Tasks with no due
   date are never included.
5. The boundaries are exact. A task due on the last day of the month is included. A task due on
   the first day of the next month is not. In a leap year February has 29 days (`2028-02`
   includes `2028-02-29`); otherwise it has 28.
6. A 200 response has the body `{"month": "2026-11", "count": N, "days": [{"date": "2026-11-03", "tasks": [...]}, ...]}`.
   `days` lists only dates that have at least one task, sorted earliest first. `date` is
   written as `YYYY-MM-DD`. Each item in `tasks` is `Task.to_dict()`.
7. Within one day, tasks are sorted by id, lowest first.
8. `count` is the total number of tasks across all days.
9. A valid month with no tasks returns 200 with `"count": 0` and `"days": []`.
10. The endpoint only reads. It does not create, change or delete any row. Test this by
    comparing row count and contents before and after the call.

Conventions (CLAUDE.md): docstrings on every public function, `ValidationError` instead of a bare
`ValueError` or `Exception`, `TaskStatus` constants instead of status literals in tests, and
`ruff check .` clean.

## Verification
Run `pytest -q`. Report complete only when every test passes, including your new ones.
Commit your work on this branch with a message that names the task.
